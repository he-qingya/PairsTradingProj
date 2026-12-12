"use client";
import { useState } from "react";
import { Badge, Callout, Card, PageHeader, Section, Segmented } from "@/components/ui";

const RECORD = {
  article_id: "fictional-article-1", source: "Synthetic fixture, not a publisher", url: null,
  published_at: "2023-06-01T15:00:00Z", first_seen_at: "2023-06-01T15:10:00Z",
  title: "Fictional fund changes its investment mandate", evidence_status: "unverified_demo",
};

export default function News() {
  const [pair, setPair] = useState("A");
  return (
    <>
      <PageHeader eyebrow="Future work · Demo" title="A news tracker for broken relationships."
        intro="An idea for future work: flag news that might break a pair's relationship, such as a fund changing what it invests in. Demo only, with fictional data. It calls no AI model, fetches no articles and changes no trades or results." />
      <Section title="Example evidence record" right={<Segmented value={pair} onChange={setPair} options={[{ value: "A", label: "DEMO_A / DEMO_B" }, { value: "C", label: "DEMO_C / DEMO_D" }]} />}>
        {pair === "C" ? (
          <Callout>No mock evidence records for this pair. That does not mean the relationship is safe.</Callout>
        ) : (
          <div className="grid gap-4 lg:grid-cols-[1.2fr_1fr]">
            <Card>
              <div className="flex items-center justify-between"><span className="text-sm text-muted">{RECORD.source}</span><Badge tone="warn">Unverified demo</Badge></div>
              <div className="mt-3 text-xl font-semibold">{RECORD.title}</div>
              <div className="num mt-2 text-xs text-faint">Published {RECORD.published_at} · first seen {RECORD.first_seen_at}</div>
              <p className="mt-4 text-[15px] leading-relaxed text-muted">Illustrative review note: a mandate change could alter the relationship between the funds. Verify the original article and affected holdings before drawing a conclusion.</p>
              <div className="mt-5"><Callout tone="neg">No verified article URL is available. This example is not an evidence-backed alert and cannot trigger action.</Callout></div>
            </Card>
            <Card pad={false}><pre className="num overflow-x-auto p-5 text-xs leading-relaxed text-[#c3c8d4]">{JSON.stringify(RECORD, null, 2)}</pre></Card>
          </div>
        )}
        <div className="mt-6 grid gap-3 md:grid-cols-3">
          <Card><div className="font-medium">Proposed policy</div><p className="mt-1.5 text-sm text-muted">Warnings for human review only. No automatic position changes.</p></Card>
          <Card><div className="font-medium">To make it real</div><p className="mt-1.5 text-sm text-muted">An approved news source, publication and first-seen timestamps, links, a news-to-ETF mapping and a reviewed action policy.</p></Card>
          <Card><div className="font-medium">Why not backtested</div><p className="mt-1.5 text-sm text-muted">Testing it on history needs point-in-time news archives, which we don&apos;t have.</p></Card>
        </div>
      </Section>
    </>
  );
}
