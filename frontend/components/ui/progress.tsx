"use client";

import * as React from "react";
import * as ProgressPrimitive from "@radix-ui/react-progress";

import { cn } from "@/lib/utils";

const Progress = React.forwardRef<
  React.ElementRef<typeof ProgressPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof ProgressPrimitive.Root>
>(({ className, value, ...props }, ref) => (
  <ProgressPrimitive.Root
    ref={ref}
    className={cn(
      "relative h-[3px] w-full overflow-hidden rounded-full bg-white/[0.06]",
      className,
    )}
    {...props}
  >
    <ProgressPrimitive.Indicator
      className="h-full w-full flex-1 transition-all duration-700 ease-out relative"
      style={{ transform: `translateX(-${100 - (value || 0)}%)` }}
    >
      {/* Gradient fill */}
      <div className="absolute inset-0 bg-gradient-to-r from-indigo-600 via-indigo-400 to-violet-400 rounded-full" />
      {/* Shimmer sweep */}
      <div
        className="absolute inset-0 rounded-full"
        style={{
          background:
            "linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.25) 50%, transparent 100%)",
          backgroundSize: "200% 100%",
          animation: "shimmer 2s linear infinite",
        }}
      />
      {/* Leading glow dot */}
      <div className="absolute right-0 top-1/2 -translate-y-1/2 w-3 h-3 -mr-1 rounded-full bg-indigo-400 blur-sm opacity-80" />
    </ProgressPrimitive.Indicator>
  </ProgressPrimitive.Root>
));
Progress.displayName = ProgressPrimitive.Root.displayName;

export { Progress };
