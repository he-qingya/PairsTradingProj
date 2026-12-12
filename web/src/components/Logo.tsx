/** Two lines that drift apart and come back together: the whole strategy in one mark. */
export default function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden>
      <rect x="0.5" y="0.5" width="31" height="31" rx="9" fill="url(#lg-bg)" stroke="rgba(255,255,255,0.12)" />
      <path d="M6 20c4 0 5-9 10-9s6 9 10 9" stroke="#7aa2ff" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M6 12c4 0 5 9 10 9s6-9 10-9" stroke="#a78bfa" strokeWidth="2.2" strokeLinecap="round" opacity="0.9" />
      <defs>
        <linearGradient id="lg-bg" x1="0" y1="0" x2="32" y2="32">
          <stop stopColor="#141a2a" />
          <stop offset="1" stopColor="#0a0d16" />
        </linearGradient>
      </defs>
    </svg>
  );
}
