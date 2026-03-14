import gc
import logging
from pathlib import Path

import numpy as np
import torch
import torchaudio
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import normalize

if not hasattr(torchaudio, "list_audio_backends"):
    torchaudio.list_audio_backends = lambda: ["ffmpeg"]  # type: ignore[attr-defined]
if not hasattr(torchaudio, "get_audio_backend"):
    torchaudio.get_audio_backend = lambda: "ffmpeg"  # type: ignore[attr-defined]

import functools  # noqa: E402

import huggingface_hub  # noqa: E402
from requests.exceptions import HTTPError as _RequestsHTTPError  # noqa: E402

try:
    from huggingface_hub.errors import EntryNotFoundError as _EntryNotFoundError  # noqa: E402
except ImportError:
    _EntryNotFoundError = None  # type: ignore[assignment,misc]

_original_hf_hub_download = huggingface_hub.hf_hub_download


@functools.wraps(_original_hf_hub_download)
def _patched_hf_hub_download(*args, **kwargs):  # type: ignore[no-untyped-def]
    if "use_auth_token" in kwargs:
        kwargs["token"] = kwargs.pop("use_auth_token")
    try:
        return _original_hf_hub_download(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001
        if _EntryNotFoundError is not None and isinstance(exc, _EntryNotFoundError):
            raise _RequestsHTTPError(f"404 Client Error: {exc}") from exc
        raise


huggingface_hub.hf_hub_download = _patched_hf_hub_download

from speechbrain.inference.speaker import EncoderClassifier  # noqa: E402

from app.core.config import settings
from app.models.schemas import Transcription

logger = logging.getLogger(__name__)

_MIN_SEGMENT_DURATION = 0.5

_TARGET_SAMPLE_RATE = 16000

_MIN_SPEAKERS = 2
_MAX_SPEAKERS_DEFAULT = 8


class SpeakerDiarizer:
    def __init__(self) -> None:
        self._classifier: EncoderClassifier | None = None
        self._device = settings.diarization_device
        self._max_speakers = settings.diarization_max_speakers

        logger.info(
            "SpeakerDiarizer configured: device=%s, max_speakers=%d",
            self._device,
            self._max_speakers,
        )

    def _ensure_model_loaded(self) -> EncoderClassifier:
        if self._classifier is None:
            logger.info(
                "Loading SpeechBrain ECAPA-TDNN speaker encoder (device=%s)...", self._device
            )

            run_opts = {"device": self._device} if self._device != "auto" else {}
            if self._device == "auto":
                run_opts = {"device": "cuda" if torch.cuda.is_available() else "cpu"}

            self._classifier = EncoderClassifier.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb",
                savedir="models/spkrec-ecapa-voxceleb",
                run_opts=run_opts,
            )
            logger.info("ECAPA-TDNN speaker encoder loaded successfully")
        return self._classifier

    def unload_model(self) -> None:
        if self._classifier is None:
            return

        logger.info("Unloading ECAPA-TDNN speaker encoder to free memory...")
        del self._classifier
        self._classifier = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        logger.info("ECAPA-TDNN speaker encoder unloaded")

    def diarize(self, audio_path: Path, transcription: Transcription) -> Transcription:
        segments = transcription.segments
        if len(segments) <= 1:
            logger.info("Skipping diarization: only %d segment(s)", len(segments))
            return transcription

        logger.info("Starting speaker diarization for %d segments", len(segments))

        waveform, sample_rate = torchaudio.load(str(audio_path))

        if sample_rate != _TARGET_SAMPLE_RATE:
            resampler = torchaudio.transforms.Resample(sample_rate, _TARGET_SAMPLE_RATE)
            waveform = resampler(waveform)
            sample_rate = _TARGET_SAMPLE_RATE

        if waveform.shape[0] > 1:
            waveform = waveform.mean(dim=0, keepdim=True)

        total_samples = waveform.shape[1]

        classifier = self._ensure_model_loaded()
        embeddings: list[np.ndarray] = []
        embeddable_indices: list[int] = []
        short_indices: list[int] = []

        for i, seg in enumerate(segments):
            duration = seg.end_time - seg.start_time
            if duration < _MIN_SEGMENT_DURATION:
                short_indices.append(i)
                continue

            start_sample = int(seg.start_time * sample_rate)
            end_sample = min(int(seg.end_time * sample_rate), total_samples)

            if end_sample <= start_sample:
                short_indices.append(i)
                continue

            audio_slice = waveform[:, start_sample:end_sample]

            with torch.no_grad():
                emb = classifier.encode_batch(audio_slice)
                embeddings.append(emb.squeeze().cpu().numpy())
                embeddable_indices.append(i)

        if len(embeddings) < 2:
            logger.info(
                "Only %d embeddable segments — not enough for clustering, keeping original labels",
                len(embeddings),
            )
            return transcription

        embedding_matrix = np.stack(embeddings)
        embedding_matrix = normalize(embedding_matrix)  # L2-normalize for cosine-like metric

        n_speakers = self._detect_num_speakers(embedding_matrix)
        logger.info("Detected %d speakers from %d segments", n_speakers, len(embeddings))

        clustering = AgglomerativeClustering(
            n_clusters=n_speakers,
            metric="cosine",
            linkage="average",
        )
        labels = clustering.fit_predict(embedding_matrix)

        label_map: dict[int, str] = {}
        speaker_counter = 0
        for label in labels:
            if label not in label_map:
                speaker_counter += 1
                label_map[label] = f"Speaker {speaker_counter}"

        for idx, cluster_label in zip(embeddable_indices, labels, strict=True):
            segments[idx].speaker = label_map[cluster_label]

        self._assign_short_segments(segments, short_indices, embeddable_indices, labels, label_map)

        logger.info(
            "Diarization complete: %d speakers identified across %d segments",
            n_speakers,
            len(segments),
        )

        return transcription

    def _detect_num_speakers(self, embeddings: np.ndarray) -> int:
        n_samples = embeddings.shape[0]
        max_k = min(self._max_speakers, n_samples - 1)

        if max_k < 2:
            return 1

        best_k = 2
        best_score = -1.0

        for k in range(_MIN_SPEAKERS, max_k + 1):
            try:
                clustering = AgglomerativeClustering(
                    n_clusters=k,
                    metric="cosine",
                    linkage="average",
                )
                labels = clustering.fit_predict(embeddings)

                if len(set(labels)) < 2:
                    continue

                score = float(silhouette_score(embeddings, labels, metric="cosine"))
                logger.debug("Silhouette score for k=%d: %.4f", k, score)

                if score > best_score:
                    best_score = score
                    best_k = k

            except Exception:
                logger.debug("Clustering failed for k=%d, skipping", k, exc_info=True)
                continue

        logger.info(
            "Speaker count auto-detection: best_k=%d, silhouette=%.4f",
            best_k,
            best_score,
        )
        return best_k

    @staticmethod
    def _assign_short_segments(
        segments: list,
        short_indices: list[int],
        embeddable_indices: list[int],
        labels: np.ndarray,
        label_map: dict[int, str],
    ) -> None:
        if not short_indices or not embeddable_indices:
            return

        emb_times = [
            (segments[idx].start_time + segments[idx].end_time) / 2 for idx in embeddable_indices
        ]

        for short_idx in short_indices:
            seg_mid = (segments[short_idx].start_time + segments[short_idx].end_time) / 2
            nearest_pos = int(np.argmin([abs(t - seg_mid) for t in emb_times]))
            nearest_label = labels[nearest_pos]
            segments[short_idx].speaker = label_map[nearest_label]


speaker_diarizer = SpeakerDiarizer()
