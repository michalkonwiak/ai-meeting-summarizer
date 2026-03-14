"use client";

import React from "react";
import {
  CheckCircle2,
  XCircle,
  Loader2,
  Upload,
  Mic,
  Sparkles,
  FolderCheck,
} from "lucide-react";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";

interface ProcessingStatusProps {
  status: string;
  stage?: string;
  progress?: number;
  message?: string;
  error?: string;
}

const STEPS = [
  {
    id: "upload",
    label: "Upload",
    description: "File received",
    icon: Upload,
    stages: ["uploading", "uploaded", "upload_to_blob"],
  },
  {
    id: "transcribe",
    label: "Transcription",
    description: "Converting speech to text",
    icon: Mic,
    stages: [
      "transcribing",
      "start_transcription",
      "wait_transcription",
      "fetch_transcription",
    ],
  },
  {
    id: "analyze",
    label: "Analysis",
    description: "Extracting insights",
    icon: Sparkles,
    stages: ["analyzing", "generate_summary"],
  },
  {
    id: "done",
    label: "Complete",
    description: "Ready to view",
    icon: FolderCheck,
    stages: ["cleanup", "done", "completed"],
  },
];

const stageLabels: Record<string, string> = {
  uploading: "Uploading file…",
  uploaded: "File received",
  upload_to_blob: "Storing in cloud…",
  transcribing: "Transcription starting…",
  start_transcription: "Initializing transcription…",
  wait_transcription: "Transcribing audio…",
  fetch_transcription: "Fetching transcript…",
  analyzing: "Analyzing content…",
  generate_summary: "Generating summary…",
  cleanup: "Finalizing…",
  done: "Processing complete",
  completed: "Done",
};

function getActiveStepIndex(status: string, stage?: string): number {
  if (status === "completed" || stage === "done" || stage === "cleanup")
    return 3;
  if (status === "failed") return -1;

  const token = stage ?? status;
  for (let i = STEPS.length - 1; i >= 0; i--) {
    if (STEPS[i].stages.includes(token)) return i;
  }
  // pending / unknown → step 0
  return 0;
}

type StepState = "done" | "active" | "pending";

function getStepState(
  stepIndex: number,
  activeIndex: number,
  status: string,
): StepState {
  if (status === "completed") return "done";
  if (stepIndex < activeIndex) return "done";
  if (stepIndex === activeIndex) return "active";
  return "pending";
}

export function ProcessingStatus({
  status,
  stage,
  progress = 0,
  message,
  error,
}: ProcessingStatusProps) {
  const activeIndex = getActiveStepIndex(status, stage);
  const isFailed = status === "failed";
  const isCompleted = status === "completed";
  const isProcessing = !isCompleted && !isFailed;

  const displayMessage =
    message ?? (stage ? stageLabels[stage] : null) ?? "Processing…";

  return (
    <div className="w-full space-y-8 animate-fade-up">
      {/* Step flow */}
      <div className="relative">
        {/* Connector line */}
        <div
          className="absolute top-5 left-5 right-5 h-px bg-white/[0.06]"
          aria-hidden
        />
        {/* Filled connector */}
        <div
          className="absolute top-5 left-5 h-px bg-gradient-to-r from-indigo-600 to-indigo-400 transition-all duration-700 ease-out"
          style={{
            width: isCompleted
              ? "calc(100% - 2.5rem)"
              : activeIndex > 0
                ? `calc(${(activeIndex / (STEPS.length - 1)) * 100}% * (100% - 2.5rem) / 100%)`
                : "0%",
          }}
          aria-hidden
        />

        <div className="relative grid grid-cols-4 gap-2">
          {STEPS.map((step, i) => {
            const state = isFailed
              ? i < activeIndex
                ? "done"
                : "pending"
              : getStepState(i, activeIndex, status);
            const Icon = step.icon;

            return (
              <div key={step.id} className="flex flex-col items-center gap-2.5">
                {/* Circle */}
                <div
                  className={cn(
                    "relative w-10 h-10 rounded-full flex items-center justify-center transition-all duration-500 z-10",
                    state === "done" &&
                      "bg-indigo-600/20 border border-indigo-500/40 text-indigo-400",
                    state === "active" &&
                      !isFailed &&
                      "bg-indigo-600/15 border border-indigo-500/50 text-indigo-300 animate-pulse-glow",
                    state === "pending" &&
                      "bg-white/[0.03] border border-white/[0.08] text-muted-foreground/40",
                  )}
                >
                  {state === "done" ? (
                    <CheckCircle2 className="w-4 h-4 text-indigo-400" />
                  ) : state === "active" && isProcessing ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Icon className="w-4 h-4" />
                  )}
                </div>

                {/* Label */}
                <div className="text-center space-y-0.5">
                  <p
                    className={cn(
                      "text-xs font-medium leading-none transition-colors duration-300",
                      state === "done" && "text-indigo-400",
                      state === "active" && "text-foreground",
                      state === "pending" && "text-muted-foreground/40",
                    )}
                  >
                    {step.label}
                  </p>
                  <p
                    className={cn(
                      "text-[11px] leading-none transition-colors duration-300 hidden sm:block",
                      state === "active"
                        ? "text-muted-foreground"
                        : "text-muted-foreground/30",
                    )}
                  >
                    {step.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Progress bar + current message */}
      {isProcessing && (
        <div className="space-y-2.5">
          <Progress value={progress} />
          <div className="flex items-center justify-between">
            <p className="text-xs text-muted-foreground">{displayMessage}</p>
            <span className="text-xs tabular-nums text-muted-foreground/60">
              {progress}%
            </span>
          </div>
        </div>
      )}

      {/* Completed banner */}
      {isCompleted && (
        <div className="flex items-center gap-3 px-4 py-3.5 rounded-xl border border-emerald-500/20 bg-emerald-500/[0.07] animate-fade-up">
          <div className="w-7 h-7 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center flex-shrink-0">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          </div>
          <div>
            <p className="text-sm font-medium text-emerald-300">
              Analysis complete
            </p>
            <p className="text-xs text-emerald-500/70 mt-0.5">
              Your results are ready below
            </p>
          </div>
        </div>
      )}

      {/* Error banner */}
      {isFailed && error && (
        <div className="flex items-start gap-3 px-4 py-3.5 rounded-xl border border-red-500/20 bg-red-500/[0.07] animate-fade-up">
          <div className="w-7 h-7 rounded-lg bg-red-500/15 border border-red-500/30 flex items-center justify-center flex-shrink-0 mt-0.5">
            <XCircle className="w-3.5 h-3.5 text-red-400" />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-red-300">
              Processing failed
            </p>
            <p className="text-xs text-red-400/70 mt-1 break-words leading-relaxed">
              {error}
            </p>
          </div>
        </div>
      )}

      {/* Hint */}
      {isProcessing && (
        <div className="flex items-center gap-2 px-3 py-2.5 rounded-lg bg-white/[0.02] border border-white/[0.05]">
          <div className="w-1 h-1 rounded-full bg-amber-400/70 flex-shrink-0" />
          <p className="text-xs text-muted-foreground/60">
            {stage === "wait_transcription"
              ? "Long recordings (60+ min) may take up to 10 minutes"
              : "Do not close this tab — status updates automatically"}
          </p>
        </div>
      )}
    </div>
  );
}
