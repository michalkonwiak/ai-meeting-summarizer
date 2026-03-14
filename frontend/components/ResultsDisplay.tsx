"use client";

import React, { useState } from "react";
import {
  Copy,
  CheckCircle2,
  FileText,
  ListTodo,
  FileAudio,
  User,
  Clock,
  Calendar,
  Zap,
  Users,
} from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { copyToClipboard, formatDuration } from "@/lib/utils";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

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

interface ResultsDisplayProps {
  transcription: Transcription;
  summary: Summary;
}

const SPEAKER_COLORS = [
  {
    bg: "bg-indigo-500/15",
    border: "border-indigo-500/25",
    text: "text-indigo-300",
    dot: "bg-indigo-400",
  },
  {
    bg: "bg-violet-500/15",
    border: "border-violet-500/25",
    text: "text-violet-300",
    dot: "bg-violet-400",
  },
  {
    bg: "bg-sky-500/15",
    border: "border-sky-500/25",
    text: "text-sky-300",
    dot: "bg-sky-400",
  },
  {
    bg: "bg-emerald-500/15",
    border: "border-emerald-500/25",
    text: "text-emerald-300",
    dot: "bg-emerald-400",
  },
  {
    bg: "bg-amber-500/15",
    border: "border-amber-500/25",
    text: "text-amber-300",
    dot: "bg-amber-400",
  },
  {
    bg: "bg-rose-500/15",
    border: "border-rose-500/25",
    text: "text-rose-300",
    dot: "bg-rose-400",
  },
];

function getSpeakerColor(speaker: string) {
  let hash = 0;
  for (let i = 0; i < speaker.length; i++) {
    hash = speaker.charCodeAt(i) + ((hash << 5) - hash);
  }
  return SPEAKER_COLORS[Math.abs(hash) % SPEAKER_COLORS.length];
}

function SpeakerAvatar({ speaker }: { speaker: string }) {
  const color = getSpeakerColor(speaker);
  const initials = speaker.replace("Speaker ", "S").slice(0, 2).toUpperCase();
  return (
    <div
      className={cn(
        "w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 border text-[11px] font-semibold",
        color.bg,
        color.border,
        color.text,
      )}
    >
      {initials}
    </div>
  );
}

const PRIORITY_CONFIG: Record<string, { label: string; className: string }> = {
  high: {
    label: "High",
    className: "bg-red-500/10 border-red-500/20 text-red-400",
  },
  medium: {
    label: "Medium",
    className: "bg-amber-500/10 border-amber-500/20 text-amber-400",
  },
  low: {
    label: "Low",
    className: "bg-emerald-500/10 border-emerald-500/20 text-emerald-400",
  },
};

export function ResultsDisplay({
  transcription,
  summary,
}: ResultsDisplayProps) {
  const [copiedSection, setCopiedSection] = useState<string | null>(null);

  const handleCopy = async (text: string, section: string) => {
    const success = await copyToClipboard(text);
    if (success) {
      setCopiedSection(section);
      toast.success("Copied to clipboard");
      setTimeout(() => setCopiedSection(null), 2000);
    } else {
      toast.error("Failed to copy");
    }
  };

  const formatSummaryForCopy = () => {
    let text = `# Meeting Summary\n\n`;
    text += `## Overview\n${summary.overview}\n\n`;
    if (summary.key_points.length > 0) {
      text += `## Key Points\n`;
      summary.key_points.forEach((p) => (text += `- ${p}\n`));
      text += `\n`;
    }
    if (summary.decisions.length > 0) {
      text += `## Decisions\n`;
      summary.decisions.forEach((d) => (text += `- ${d}\n`));
      text += `\n`;
    }
    if (summary.action_items.length > 0) {
      text += `## Action Items\n`;
      summary.action_items.forEach((item, i) => {
        text += `${i + 1}. ${item.task}`;
        if (item.assigned_to) text += ` (${item.assigned_to})`;
        if (item.deadline) text += ` — deadline: ${item.deadline}`;
        if (item.priority) text += ` [${item.priority}]`;
        text += `\n`;
      });
      text += `\n`;
    }
    if (summary.participants?.length) {
      text += `## Participants\n`;
      summary.participants.forEach((p) => (text += `- ${p}\n`));
    }
    return text;
  };

  const formatTranscriptionForCopy = () => {
    let text = `# Meeting Transcription\n\n`;
    if (transcription.duration)
      text += `Duration: ${formatDuration(transcription.duration)}\n`;
    if (transcription.language) text += `Language: ${transcription.language}\n`;
    text += `\n---\n\n`;
    transcription.segments.forEach((seg) => {
      text += `**${seg.speaker}** (${formatDuration(seg.start_time)})\n${seg.text}\n\n`;
    });
    return text;
  };

  return (
    <div className="w-full animate-fade-up">
      <Tabs defaultValue="summary" className="w-full">
        {/* Tab bar */}
        <div className="flex items-center justify-between mb-6 gap-4">
          <TabsList className="flex-shrink-0">
            <TabsTrigger value="summary">
              <FileText className="w-3.5 h-3.5" />
              Summary
            </TabsTrigger>
            <TabsTrigger value="actions">
              <ListTodo className="w-3.5 h-3.5" />
              Action Items
              {summary.action_items.length > 0 && (
                <span className="ml-1 min-w-[18px] h-[18px] px-1 rounded-full bg-primary/20 text-primary text-[10px] font-semibold flex items-center justify-center">
                  {summary.action_items.length}
                </span>
              )}
            </TabsTrigger>
            <TabsTrigger value="transcript">
              <FileAudio className="w-3.5 h-3.5" />
              Transcript
            </TabsTrigger>
          </TabsList>
        </div>

        {/* ── Summary ─────────────────────────────────────────── */}
        <TabsContent value="summary" className="space-y-4">
          {/* Copy button */}
          <div className="flex justify-end">
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleCopy(formatSummaryForCopy(), "summary")}
            >
              {copiedSection === "summary" ? (
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
              Copy summary
            </Button>
          </div>

          {/* Overview */}
          <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-5 inset-highlight space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground/50">
              Overview
            </p>
            <p className="text-sm leading-relaxed text-foreground/85">
              {summary.overview}
            </p>
          </div>

          {/* Key points */}
          {summary.key_points.length > 0 && (
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-5 inset-highlight space-y-3">
              <p className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground/50">
                Key Points
              </p>
              <ul className="space-y-2.5">
                {summary.key_points.map((point, i) => (
                  <li key={i} className="flex items-start gap-3">
                    <div className="w-1.5 h-1.5 rounded-full bg-primary/60 flex-shrink-0 mt-[7px]" />
                    <span className="text-sm leading-relaxed text-foreground/80">
                      {point}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Decisions */}
          {summary.decisions.length > 0 && (
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-5 inset-highlight space-y-3">
              <p className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground/50">
                Decisions Made
              </p>
              <ul className="space-y-2.5">
                {summary.decisions.map((decision, i) => (
                  <li key={i} className="flex items-start gap-3">
                    <div className="w-5 h-5 rounded-full bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                      <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                    </div>
                    <span className="text-sm leading-relaxed text-foreground/80">
                      {decision}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Participants */}
          {summary.participants && summary.participants.length > 0 && (
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-5 inset-highlight space-y-3">
              <div className="flex items-center gap-2">
                <p className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground/50">
                  Participants
                </p>
                <span className="text-[11px] text-muted-foreground/40">
                  · {summary.participants.length}
                </span>
              </div>
              <div className="flex flex-wrap gap-2">
                {summary.participants.map((participant, i) => (
                  <div
                    key={i}
                    className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/[0.04] border border-white/[0.08] text-sm text-foreground/70"
                  >
                    <User className="w-3 h-3 text-muted-foreground/50" />
                    {participant}
                  </div>
                ))}
              </div>
            </div>
          )}
        </TabsContent>

        {/* ── Action Items ─────────────────────────────────────── */}
        <TabsContent value="actions" className="space-y-4">
          <div className="flex justify-end">
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                const text = summary.action_items
                  .map(
                    (item, i) =>
                      `${i + 1}. ${item.task}${item.assigned_to ? ` (${item.assigned_to})` : ""}${item.deadline ? ` — ${item.deadline}` : ""}`,
                  )
                  .join("\n");
                handleCopy(text, "actions");
              }}
            >
              {copiedSection === "actions" ? (
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
              Copy all
            </Button>
          </div>

          {summary.action_items.length > 0 ? (
            <div className="space-y-2.5">
              {summary.action_items.map((item, index) => {
                const priorityKey = item.priority?.toLowerCase() ?? "";
                const priorityCfg = PRIORITY_CONFIG[priorityKey];
                return (
                  <div
                    key={index}
                    className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-4 inset-highlight hover:bg-white/[0.04] transition-colors duration-200 group"
                  >
                    <div className="flex items-start gap-3.5">
                      {/* Index */}
                      <div className="w-6 h-6 rounded-full bg-white/[0.05] border border-white/[0.08] flex items-center justify-center flex-shrink-0 text-[11px] font-semibold text-muted-foreground mt-0.5">
                        {index + 1}
                      </div>

                      <div className="flex-1 space-y-2.5 min-w-0">
                        <p className="text-sm font-medium text-foreground/90 leading-relaxed">
                          {item.task}
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {item.assigned_to && (
                            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] border bg-sky-500/10 border-sky-500/20 text-sky-400">
                              <Users className="w-2.5 h-2.5" />
                              {item.assigned_to}
                            </span>
                          )}
                          {item.deadline && (
                            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] border bg-amber-500/10 border-amber-500/20 text-amber-400">
                              <Calendar className="w-2.5 h-2.5" />
                              {item.deadline}
                            </span>
                          )}
                          {priorityCfg && (
                            <span
                              className={cn(
                                "inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] border",
                                priorityCfg.className,
                              )}
                            >
                              <Zap className="w-2.5 h-2.5" />
                              {priorityCfg.label}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center py-16 gap-3 text-center">
              <div className="w-12 h-12 rounded-2xl bg-white/[0.03] border border-white/[0.07] flex items-center justify-center">
                <ListTodo className="w-5 h-5 text-muted-foreground/40" />
              </div>
              <p className="text-sm text-muted-foreground/50">
                No action items found
              </p>
            </div>
          )}
        </TabsContent>

        {/* ── Transcript ───────────────────────────────────────── */}
        <TabsContent value="transcript" className="space-y-4">
          {/* Meta bar */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              {transcription.duration != null && (
                <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
                  <Clock className="w-3 h-3" />
                  {formatDuration(transcription.duration)}
                </span>
              )}
              {transcription.language && (
                <span className="px-2 py-0.5 rounded-full text-[11px] border border-white/[0.08] bg-white/[0.04] text-muted-foreground uppercase tracking-wide font-medium">
                  {transcription.language}
                </span>
              )}
              <span className="text-xs text-muted-foreground/50">
                {transcription.segments.length} segments
              </span>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                handleCopy(formatTranscriptionForCopy(), "transcript")
              }
            >
              {copiedSection === "transcript" ? (
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
              Copy
            </Button>
          </div>

          {/* Segments */}
          <div className="space-y-1 max-h-[580px] overflow-y-auto pr-1.5 -mr-1.5">
            {transcription.segments.map((segment, index) => {
              const color = getSpeakerColor(segment.speaker);
              return (
                <div
                  key={index}
                  className="group flex items-start gap-3 px-4 py-3.5 rounded-xl hover:bg-white/[0.025] transition-colors duration-150"
                >
                  <SpeakerAvatar speaker={segment.speaker} />

                  <div className="flex-1 min-w-0 space-y-1">
                    <div className="flex items-center gap-2">
                      <span className={cn("text-xs font-semibold", color.text)}>
                        {segment.speaker}
                      </span>
                      <span className="text-[11px] text-muted-foreground/40 tabular-nums">
                        {formatDuration(segment.start_time)}
                      </span>
                      {segment.confidence != null && (
                        <span className="text-[11px] text-muted-foreground/30 tabular-nums opacity-0 group-hover:opacity-100 transition-opacity">
                          {(segment.confidence * 100).toFixed(0)}%
                        </span>
                      )}
                    </div>
                    <p className="text-sm leading-relaxed text-foreground/75">
                      {segment.text}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
