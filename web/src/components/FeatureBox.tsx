import Link from "next/link";

/** 기능 아이콘 I1 "가는 선"(로고 L1과 짝, 12-06). 32 격자, 선 2, 둥근 끝. 카드 바탕(--surface)으로 선을 끊는다. */
type Variant = "cut" | "stem" | "balance" | "score" | "wedding";

function Icon({ variant }: { variant: Variant }) {
  if (variant === "score") {
    // 피아노 악보: 오선 위 음표 두 개
    return (
      <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <path d="M3,9 H29 M3,14 H29 M3,19 H29 M3,24 H29" stroke="var(--wave-plain-2)" strokeWidth="1.6" strokeLinecap="round" />
        <ellipse cx="11" cy="21.5" rx="3.2" ry="2.4" transform="rotate(-20 11 21.5)" fill="var(--text)" />
        <path d="M14,21 V7" stroke="var(--text)" strokeWidth="2" strokeLinecap="round" />
        <ellipse cx="22" cy="16.5" rx="3.2" ry="2.4" transform="rotate(-20 22 16.5)" fill="var(--accent)" />
        <path d="M25,16 V4" stroke="var(--accent)" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }
  if (variant === "wedding") {
    // 축가: 겹친 두 반지
    return (
      <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <circle cx="12" cy="18" r="7.5" stroke="var(--text)" strokeWidth="2.2" />
        <circle cx="20" cy="18" r="7.5" stroke="var(--accent)" strokeWidth="2.2" />
        <path d="M17.5,6.5 L20,9 L22.5,6.5" stroke="var(--accent)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (variant === "cut") {
    // MR 만들기: 마이크 + 빨간 사선
    return (
      <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <g stroke="var(--text)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <rect x="11.5" y="4" width="9" height="15" rx="4.5" />
          <path d="M7.5,15 a8.5,8.5 0 0 0 17,0" />
          <path d="M16,23.5 V28 M11.5,28 H20.5" />
        </g>
        <path d="M6,5 L26,27" stroke="var(--surface)" strokeWidth="6" strokeLinecap="round" />
        <path d="M6,5 L26,27" stroke="var(--accent)" strokeWidth="2.4" strokeLinecap="round" />
      </svg>
    );
  }
  if (variant === "stem") {
    // 악기 분리: 한 줄기가 세 갈래로
    return (
      <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <g stroke="var(--text)" strokeWidth="2" strokeLinecap="round">
          <path d="M5,16 H13 C19,16 19,7 25,7" />
          <path d="M13,16 H25" />
          <path d="M13,16 C19,16 19,25 25,25" />
        </g>
        <circle cx="5" cy="16" r="2.4" fill="var(--text)" />
        <circle cx="26.5" cy="7" r="2.6" fill="var(--accent)" />
        <circle cx="26.5" cy="16" r="2.6" fill="var(--text)" />
        <circle cx="26.5" cy="25" r="2.6" fill="var(--text)" />
      </svg>
    );
  }
  // 음량 밸런싱: 기준선에 정렬된 페이더
  return (
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <path d="M3,16 H29" stroke="var(--accent)" strokeWidth="2" strokeLinecap="round" strokeDasharray="1 3.2" />
      <path d="M8,4 V28 M16,4 V28 M24,4 V28" stroke="var(--wave-plain-2)" strokeWidth="2" strokeLinecap="round" />
      <g fill="var(--surface)" stroke="var(--text)" strokeWidth="2">
        <rect x="4.5" y="13" width="7" height="6" rx="2" />
        <rect x="12.5" y="13" width="7" height="6" rx="2" />
        <rect x="20.5" y="13" width="7" height="6" rx="2" />
      </g>
    </svg>
  );
}

export function FeatureBox({
  href,
  badge,
  available,
  variant,
  title,
  subtitle,
  description,
  button,
}: {
  href: string;
  badge: string;
  available: boolean;
  variant: Variant;
  title: string;
  subtitle: string;
  description: string;
  button: string;
}) {
  return (
    <Link
      href={href}
      className="group flex-1 min-w-[260px] rounded-xl border border-line bg-surface p-6 flex flex-col gap-4 transition-colors hover:border-accent/60"
    >
      <div className="flex items-center justify-between">
        <Icon variant={variant} />
        <span
          className={`font-mono text-[11px] tracking-wide rounded-full px-2 py-1 ${
            available
              ? "bg-accent text-accent-ink"
              : "border border-line text-ink-dim"
          }`}
        >
          {badge}
        </span>
      </div>
      <div>
        <h3 className="text-xl font-semibold">{title}</h3>
        <p className="font-mono text-xs text-ink-dimmer mt-1">{subtitle}</p>
      </div>
      <p className="text-sm text-ink-dim leading-relaxed">{description}</p>
      <span className="mt-auto text-sm font-medium text-ink group-hover:text-accent">
        [ {button} ]
      </span>
    </Link>
  );
}
