import { AlertTriangle, CircleX } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

/** Amber warning box for missing setup/invalid input; `error` switches to red for failures. */
export function Notice({ children, error }: { children: ReactNode; error?: boolean }) {
  const Icon = error ? CircleX : AlertTriangle;
  return (
    <div
      role={error ? "alert" : undefined}
      className={cn(
        "flex gap-2 rounded-lg border p-2.5 text-xs",
        error
          ? "border-red-500/40 bg-red-500/10 text-red-200"
          : "border-amber-500/40 bg-amber-500/10 text-amber-200",
      )}
    >
      <Icon className="size-4 shrink-0" />
      <div className="min-w-0 break-words">{children}</div>
    </div>
  );
}
