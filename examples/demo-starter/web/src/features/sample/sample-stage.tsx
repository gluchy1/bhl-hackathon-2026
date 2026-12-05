import { Sparkles } from "lucide-react";
import type { SampleResult } from "@/api/generated/api.schemas";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

/**
 * Main visualization area inside DemoPage (`children`).
 * Replace this stage with charts, tables, media previews, or an interactive canvas for your demo.
 */
export function SampleStage({ result }: { result?: SampleResult | null }) {
  if (!result) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-3 text-center text-muted-foreground">
        <Sparkles className="size-8 text-sky-400/70" />
        <div className="max-w-sm space-y-1">
          <p className="text-sm font-medium text-foreground">Ready to run</p>
          <p className="text-xs">
            Pick an example or edit the input on the left, then click{" "}
            <span className="font-medium text-foreground">Run analysis</span> to see the step
            progress, cached output, and term breakdown here.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-2">
            <CardTitle>Top terms breakdown</CardTitle>
            <Badge variant="secondary">{result.top_terms.length} terms</Badge>
          </div>
          <CardDescription>{result.summary}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {result.top_terms.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No terms matched the minimum length filter.
            </p>
          ) : (
            result.top_terms.map((item) => (
              <div key={item.term} className="flex flex-col gap-1">
                <div className="flex items-baseline justify-between text-sm">
                  <span className="font-medium">{item.term}</span>
                  <span className="text-xs text-muted-foreground tabular-nums">
                    {item.count} ({item.share_pct.toFixed(1)}%)
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-sky-400 transition-[width] duration-300"
                    style={{ width: `${Math.min(100, Math.max(4, item.share_pct))}%` }}
                  />
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
