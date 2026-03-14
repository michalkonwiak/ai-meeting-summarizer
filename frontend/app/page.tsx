"use client";

import React, { useState, useEffect, useCallback } from "react";
import { FileUpload } from "@/components/FileUpload";
import { ProcessingStatus } from "@/components/ProcessingStatus";
import { ResultsDisplay } from "@/components/ResultsDisplay";
import { Button } from "@/components/ui/button";
import {
  ArrowLeft,
  RefreshCw,
  CheckCircle2,
  Mic,
  Sparkles,
  ListTodo,
} from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const POLLING_INTERVAL = 5000;

interface TaskStatus {
  task_id: string;
  status: string;
  stage?: string;
  progress?: number;
  message?: string;
  error?: string;
  created_at: string;
  updated_at: string;
}

interface ActionItem {
  task: string;
  assigned_to?: string | null;
  deadline?: string | null;
  priority?: string | null;
}

interface Summary {
  overview: string;
  key_points: string[];
  decisions: string[];
  action_items: ActionItem[];
  participants?: string[] | null;
}

interface TranscriptionSegment {
  speaker: string;
  text: string;
  start_time: number;
  end_time: number;
  confidence?: number;
}

interface Transcription {
  full_text: string;
  segments: TranscriptionSegment[];
  duration?: number;
  language?: string;
}

interface TaskResult {
  task_id: string;
  transcription: Transcription;
  summary: Summary;
  completed_at: string;
}

const FEATURES = [
  {
    icon: Mic,
    label: "Speaker diarization",
    description: "Automatic detection and labeling of each participant",
  },
  {
    icon: Sparkles,
    label: "AI summaries",
    description: "Structured overview, key points and decisions",
  },
  {
    icon: ListTodo,
    label: "Action items",
    description: "Tasks, owners and deadlines extracted automatically",
  },
];

export default function Home() {
  const [appState, setAppState] = useState<
    "upload" | "processing" | "completed"
  >("upload");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null);
  const [result, setResult] = useState<TaskResult | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  const handleFileUpload = useCallback(async (file: File) => {
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(`${API_URL}/api/v1/meetings/upload`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(
          errorData.detail || `Upload failed: ${response.statusText}`,
        );
      }

      const data = await response.json();
      setTaskId(data.task_id);
      setAppState("processing");
      toast.success("File uploaded successfully");
    } catch (error) {
      console.error("Upload error:", error);
      toast.error(
        error instanceof Error ? error.message : "Failed to upload file",
      );
      setIsUploading(false);
    }
  }, []);

  const fetchTaskResult = useCallback(async (id: string) => {
    try {
      const response = await fetch(`${API_URL}/api/v1/meetings/result/${id}`);
      if (!response.ok)
        throw new Error(`Failed to fetch result: ${response.statusText}`);
      const data: TaskResult = await response.json();
      setResult(data);
      setAppState("completed");
      setIsUploading(false);
      toast.success("Analysis complete");
    } catch (error) {
      console.error("Result fetch error:", error);
      toast.error("Failed to fetch results");
    }
  }, []);

  const fetchTaskStatus = useCallback(
    async (id: string) => {
      try {
        const response = await fetch(`${API_URL}/api/v1/meetings/status/${id}`);
        if (!response.ok)
          throw new Error(`Failed to fetch status: ${response.statusText}`);
        const data: TaskStatus = await response.json();
        setTaskStatus(data);

        if (data.status === "completed") {
          await fetchTaskResult(id);
        }
        if (data.status === "failed") {
          setIsUploading(false);
          toast.error("Processing failed");
        }
      } catch (error) {
        console.error("Status fetch error:", error);
        toast.error("Failed to fetch task status");
      }
    },
    [fetchTaskResult],
  );

  useEffect(() => {
    if (!taskId || appState !== "processing") return;
    fetchTaskStatus(taskId);
    const intervalId = setInterval(
      () => fetchTaskStatus(taskId),
      POLLING_INTERVAL,
    );
    return () => clearInterval(intervalId);
  }, [taskId, appState, fetchTaskStatus]);

  const handleReset = () => {
    setAppState("upload");
    setSelectedFile(null);
    setTaskId(null);
    setTaskStatus(null);
    setResult(null);
    setIsUploading(false);
  };

  return (
    <div className="max-w-3xl mx-auto space-y-10">
      {/* ── Upload state */}
      {appState === "upload" && (
        <>
          {/* Hero */}
          <div className="pt-6 pb-2 space-y-5 animate-fade-up">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-primary/20 bg-primary/[0.07] text-xs font-medium text-primary/80">
              <span className="w-1.5 h-1.5 rounded-full bg-primary/80 animate-pulse" />
              AI-powered meeting intelligence
            </div>

            <div className="space-y-3">
              <h2 className="text-[2.75rem] font-bold leading-[1.1] tracking-tight text-gradient">
                Turn meetings
                <br />
                into clarity.
              </h2>
              <p className="text-base text-muted-foreground max-w-md leading-relaxed">
                Upload any recording and get a structured summary, action items,
                and full speaker transcript in minutes.
              </p>
            </div>

            {/* Feature chips */}
            <div className="flex flex-wrap gap-2 pt-1">
              {FEATURES.map(({ icon: Icon, label }) => (
                <div
                  key={label}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium border border-white/[0.08] bg-white/[0.03] text-muted-foreground hover:text-foreground/80 hover:border-white/[0.12] hover:bg-white/[0.05] transition-all duration-200 cursor-default"
                >
                  <Icon className="w-3 h-3 text-primary/70" />
                  {label}
                </div>
              ))}
            </div>
          </div>

          {/* Upload zone */}
          <div className="animate-fade-up" style={{ animationDelay: "80ms" }}>
            <FileUpload
              onFileSelect={setSelectedFile}
              onUploadStart={() =>
                selectedFile && handleFileUpload(selectedFile)
              }
              isUploading={isUploading}
            />
          </div>

          {/* How it works */}
          <div
            className="rounded-2xl border border-white/[0.07] bg-white/[0.02] inset-highlight p-6 space-y-5 animate-fade-up"
            style={{ animationDelay: "160ms" }}
          >
            <p className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground/50">
              How it works
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
              {[
                {
                  step: "01",
                  title: "Upload",
                  body: "Drop your audio file — MP3, WAV, M4A, FLAC and more, up to 200 MB.",
                },
                {
                  step: "02",
                  title: "Process",
                  body: "Speech is transcribed and speakers are automatically identified.",
                },
                {
                  step: "03",
                  title: "Review",
                  body: "Get a structured summary, decisions and action items ready to share.",
                },
              ].map(({ step, title, body }) => (
                <div key={step} className="space-y-2">
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] font-mono font-semibold text-primary/50">
                      {step}
                    </span>
                    <div className="h-px flex-1 bg-white/[0.06]" />
                  </div>
                  <p className="text-sm font-semibold text-foreground/80">
                    {title}
                  </p>
                  <p className="text-xs text-muted-foreground leading-relaxed">
                    {body}
                  </p>
                </div>
              ))}
            </div>
            <p className="text-[11px] text-amber-500/60 flex items-center gap-1.5">
              <span className="w-1 h-1 rounded-full bg-amber-500/60 flex-shrink-0" />
              Long recordings (60+ min) may take up to 10 minutes to process
            </p>
          </div>
        </>
      )}

      {/* ── Processing state ─────────────────────────────────── */}
      {appState === "processing" && taskStatus && (
        <div className="space-y-8 animate-fade-up">
          {/* Top bar */}
          <div className="flex items-center justify-between">
            <Button
              variant="ghost"
              size="sm"
              onClick={handleReset}
              className="gap-2"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Cancel
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => taskId && fetchTaskStatus(taskId)}
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh
            </Button>
          </div>

          {/* Heading */}
          <div className="space-y-1">
            <h3 className="text-xl font-semibold tracking-tight">
              Processing your recording
            </h3>
            <p className="text-sm text-muted-foreground">
              This may take a few minutes — feel free to keep this tab open.
            </p>
          </div>

          <ProcessingStatus
            status={taskStatus.status}
            stage={taskStatus.stage}
            progress={taskStatus.progress}
            message={taskStatus.message}
            error={taskStatus.error}
          />

          {/* Task ID */}
          <div className="flex items-center gap-3 px-4 py-3 rounded-xl border border-white/[0.06] bg-white/[0.02]">
            <div className="w-1.5 h-1.5 rounded-full bg-muted-foreground/30 flex-shrink-0" />
            <span className="text-xs text-muted-foreground/50">Task</span>
            <span className="text-xs font-mono text-muted-foreground/60 truncate">
              {taskId}
            </span>
          </div>
        </div>
      )}

      {/* ── Completed state ──────────────────────────────────── */}
      {appState === "completed" && result && (
        <div className="space-y-8 animate-fade-up">
          {/* Top bar */}
          <div className="flex items-center justify-between">
            <Button variant="outline" size="sm" onClick={handleReset}>
              <ArrowLeft className="w-3.5 h-3.5" />
              New recording
            </Button>
            <div className="flex items-center gap-2 text-xs text-muted-foreground/50">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500/70" />
              {new Date(result.completed_at).toLocaleString("en-US", {
                month: "short",
                day: "numeric",
                hour: "2-digit",
                minute: "2-digit",
              })}
            </div>
          </div>

          <ResultsDisplay
            transcription={result.transcription}
            summary={result.summary}
          />
        </div>
      )}
    </div>
  );
}
