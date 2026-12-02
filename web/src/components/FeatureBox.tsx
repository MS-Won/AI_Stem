import Link from "next/link";

type Badge = "사용 가능" | "준비 중";

function Icon({ variant }: { variant: "cut" | "stem" | "balance" }) {
  if (variant === "cut") {
    return (
      <svg width="40" height="28" viewBox="0 0 40 28" fill="none">
        <rect x="0" y="10" width="6" height="8" rx="1" fill="var(--wave-plain)" />
        <rect x="11" y="4" width="6" height="20" rx="1" fill="var(--wave-plain-2)" />
        <rect x="22" y="0" width="6" height="28" rx="1" fill="var(--accent)" />
        <rect x="33" y="8" width="6" height="12" rx="1" fill="var(--wave-plain)" />
      </svg>
    );
  }
  if (variant === "stem") {
    return (
      <svg width="40" height="28" viewBox="0 0 40 28" fill="none">
        <rect x="0" y="2" width="6" height="8" rx="1" fill="var(--wave-plain-2)" />
        <rect x="0" y="18" width="6" height="8" rx="1" fill="var(--wave-plain)" />
        <rect x="17" y="0" width="6" height="12" rx="1" fill="var(--accent)" />
        <rect x="17" y="16" width="6" height="12" rx="1" fill="var(--wave-plain-2)" />
        <rect x="34" y="6" width="6" height="16" rx="1" fill="var(--wave-plain)" />
      </svg>
    );
  }
  return (
    <svg width="40" height="28" viewBox="0 0 40 28" fill="none">
      <rect x="0" y="16" width="6" height="12" rx="1" fill="var(--wave-plain)" />
      <rect x="11" y="10" width="6" height="18" rx="1" fill="var(--wave-plain-2)" />
      <rect x="22" y="10" width="6" height="18" rx="1" fill="var(--accent)" />
      <rect x="33" y="10" width="6" height="18" rx="1" fill="var(--wave-plain)" />
      <line x1="0" y1="10" x2="40" y2="10" stroke="var(--line)" strokeWidth="1" strokeDasharray="2 2" />
    </svg>
  );
}

export function FeatureBox({
  href,
  badge,
  variant,
  title,
  subtitle,
  description,
  button,
}: {
  href: string;
  badge: Badge;
  variant: "cut" | "stem" | "balance";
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
            badge === "사용 가능"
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
