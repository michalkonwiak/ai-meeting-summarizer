"use client";

import React, { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, File, X, Loader2, Music } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn, formatFileSize } from "@/lib/utils";

interface FileUploadProps {
  onFileSelect: (file: File) => void;
  onUploadStart: () => void;
  isUploading?: boolean;
  acceptedFormats?: string[];
  maxSizeMB?: number;
}

export function FileUpload({
  onFileSelect,
  onUploadStart,
  isUploading = false,
  acceptedFormats = [".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm"],
  maxSizeMB = 200,
}: FileUploadProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);

  const maxSizeBytes = maxSizeMB * 1024 * 1024;

  const onDrop = useCallback(
    (acceptedFiles: File[], rejectedFiles: any[]) => {
      setError(null);

      if (rejectedFiles.length > 0) {
        const rejection = rejectedFiles[0];
        if (rejection.errors) {
          const errorCode = rejection.errors[0].code;
          if (errorCode === "file-too-large") {
            setError(`File is too large. Maximum size: ${maxSizeMB} MB`);
          } else if (errorCode === "file-invalid-type") {
            setError(
              `Invalid file format. Allowed: ${acceptedFormats.join(", ")}`,
            );
          } else {
            setError("Error uploading file");
          }
        }
        return;
      }

      if (acceptedFiles.length > 0) {
        setSelectedFile(acceptedFiles[0]);
        setError(null);
      }
    },
    [acceptedFormats, maxSizeMB],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: acceptedFormats.reduce(
      (acc, format) => {
        const mimeTypes: { [key: string]: string[] } = {
          ".mp3": ["audio/mpeg"],
          ".wav": ["audio/wav", "audio/wave"],
          ".m4a": ["audio/mp4", "audio/x-m4a"],
          ".ogg": ["audio/ogg"],
          ".flac": ["audio/flac"],
          ".webm": ["audio/webm"],
        };
        const mime = mimeTypes[format] || [];
        mime.forEach((m) => {
          acc[m] = [format];
        });
        return acc;
      },
      {} as { [key: string]: string[] },
    ),
    maxSize: maxSizeBytes,
    multiple: false,
    disabled: isUploading,
  });

  const handleRemoveFile = () => {
    setSelectedFile(null);
    setError(null);
  };

  const handleUpload = () => {
    if (selectedFile) {
      onFileSelect(selectedFile);
      onUploadStart();
    }
  };

  return (
    <div className="w-full space-y-3">
      {!selectedFile ? (
        <div
          {...getRootProps()}
          className={cn(
            "relative rounded-2xl border-2 border-dashed cursor-pointer transition-all duration-300 overflow-hidden group",
            "border-white/[0.08] hover:border-primary/40",
            isDragActive && "border-primary/60 scale-[1.01]",
            isUploading && "opacity-50 cursor-not-allowed pointer-events-none",
          )}
        >
          <input {...getInputProps()} />

          {/* Background glow on drag */}
          <div
            className={cn(
              "absolute inset-0 transition-opacity duration-300",
              isDragActive
                ? "opacity-100"
                : "opacity-0 group-hover:opacity-100",
            )}
            style={{
              background:
                "radial-gradient(ellipse 60% 50% at 50% 50%, rgba(99,102,241,0.08) 0%, transparent 70%)",
            }}
          />

          <div className="relative flex flex-col items-center justify-center gap-5 px-8 py-16 text-center">
            {/* Icon */}
            <div
              className={cn(
                "relative w-16 h-16 rounded-2xl flex items-center justify-center transition-all duration-300",
                "bg-white/[0.04] border border-white/[0.08]",
                isDragActive
                  ? "bg-primary/15 border-primary/40 glow-primary-sm scale-110"
                  : "group-hover:bg-white/[0.07] group-hover:border-white/[0.12]",
              )}
            >
              <Upload
                className={cn(
                  "w-6 h-6 transition-all duration-300",
                  isDragActive
                    ? "text-primary scale-110"
                    : "text-muted-foreground group-hover:text-foreground/70",
                )}
              />
            </div>

            {/* Text */}
            <div className="space-y-1.5">
              <p
                className={cn(
                  "text-base font-medium transition-colors duration-200",
                  isDragActive ? "text-foreground" : "text-foreground/80",
                )}
              >
                {isDragActive
                  ? "Release to upload"
                  : "Drop your audio file here"}
              </p>
              <p className="text-sm text-muted-foreground">
                or{" "}
                <span className="text-primary/80 hover:text-primary transition-colors underline underline-offset-2 cursor-pointer">
                  click to browse
                </span>
              </p>
            </div>

            {/* Format badges */}
            <div className="flex flex-wrap items-center justify-center gap-1.5">
              {acceptedFormats.map((fmt) => (
                <span
                  key={fmt}
                  className="px-2 py-0.5 rounded-full text-[11px] font-mono font-medium bg-white/[0.05] border border-white/[0.08] text-muted-foreground"
                >
                  {fmt}
                </span>
              ))}
              <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-white/[0.05] border border-white/[0.08] text-muted-foreground">
                up to {maxSizeMB} MB
              </span>
            </div>
          </div>
        </div>
      ) : (
        <div className="animate-fade-up space-y-3">
          {/* File preview card */}
          <div className="rounded-xl border border-white/[0.08] bg-white/[0.03] p-4 flex items-center gap-4 inset-highlight">
            <div className="w-10 h-10 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center flex-shrink-0">
              <Music className="w-4 h-4 text-primary" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-foreground truncate">
                {selectedFile.name}
              </p>
              <p className="text-xs text-muted-foreground mt-0.5">
                {formatFileSize(selectedFile.size)}
              </p>
            </div>
            {!isUploading && (
              <button
                onClick={handleRemoveFile}
                className="w-7 h-7 rounded-lg flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-white/[0.07] transition-all flex-shrink-0"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Upload button */}
          <Button
            onClick={handleUpload}
            disabled={isUploading}
            size="xl"
            className="w-full"
          >
            {isUploading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Processing…
              </>
            ) : (
              <>
                <Upload className="w-4 h-4" />
                Start Transcription
              </>
            )}
          </Button>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="animate-fade-up flex items-center gap-2.5 px-4 py-3 rounded-xl border border-red-500/20 bg-red-500/[0.07]">
          <div className="w-1.5 h-1.5 rounded-full bg-red-400 flex-shrink-0" />
          <p className="text-sm text-red-400">{error}</p>
        </div>
      )}
    </div>
  );
}
