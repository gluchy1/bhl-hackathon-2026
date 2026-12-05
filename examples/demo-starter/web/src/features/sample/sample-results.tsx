import type { SampleResult } from "@/api/generated/api.schemas";
import { Footnote, PanelSection } from "@/components/panel-section";
import { Headline, Stat, StatList } from "@/components/stat";

export function SampleResults({ result }: { result: SampleResult }) {
  return (
    <>
      <PanelSection>
        <Headline
          value={`${result.readiness_score.toFixed(1)}`}
          label="/ 100 readiness"
          detail={result.summary}
        />
      </PanelSection>

      <PanelSection title="Metrics">
        <StatList>
          <Stat label="Words" value={result.word_count} />
          <Stat label="Unique words" value={result.unique_words} />
          <Stat label="Lexical diversity" value={`${result.lexical_diversity_pct.toFixed(1)}%`} />
          <Stat label="Avg word length" value={`${result.avg_word_length.toFixed(2)} chars`} />
          <Stat label="Cache" value={result.cached ? "Disk cache hit" : "Fresh compute"} />
        </StatList>
      </PanelSection>

      <Footnote method="Composite score weights length (35%), lexical diversity (45%), and keyword density (20%). Results are persisted by request hash under data/processed/sample/.">
        Offline reference pipeline — duplicate this module to prototype a new idea.
      </Footnote>
    </>
  );
}
