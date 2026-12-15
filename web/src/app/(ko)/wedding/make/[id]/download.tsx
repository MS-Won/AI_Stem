"use client";

import { useState } from "react";

/**
 * 한글 파일 이름으로 받기. 저장소 서명 링크의 download 이름은 일부 브라우저(특히 휴대폰)에서
 * %EB%B3%B8… 처럼 인코딩된 채 저장돼서, 파일을 받아 브라우저에서 이름을 직접 붙인다.
 * 받기에 실패하면 서명 링크로 그대로 이동한다.
 */
export function DownloadButton({ url, name, className, children }: { url: string; name: string; className: string; children: React.ReactNode }) {
  const [busy, setBusy] = useState(false);

  async function get(e: React.MouseEvent<HTMLAnchorElement>) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error(String(res.status));
      const href = URL.createObjectURL(await res.blob());
      const a = document.createElement("a");
      a.href = href;
      a.download = name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(href), 60_000);
    } catch {
      window.location.href = url;
    } finally {
      setBusy(false);
    }
  }

  return (
    <a className={className} href={url} download={name} onClick={get} aria-busy={busy}>
      {busy ? "받는 중…" : children}
    </a>
  );
}
