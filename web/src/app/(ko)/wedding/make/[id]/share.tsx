"use client";

import { useState } from "react";

const SHARE_URL = "https://ladidalab.com/wedding?utm_source=share&utm_medium=friend&utm_campaign=wedding";
const SHARE_TEXT = "축가 MR, 여기서 1분이면 만들어져요. 보컬 제거·키 조절·자르기까지 지금 무료예요!";

/** 친구에게 공유: 휴대폰은 공유 창(카카오톡 선택), 컴퓨터는 링크 복사. */
export function ShareButton() {
  const [copied, setCopied] = useState(false);

  async function share() {
    if (typeof navigator.share === "function") {
      try {
        await navigator.share({ title: "Ladida Wedding · 축가 MR 만들기", text: SHARE_TEXT, url: SHARE_URL });
        return;
      } catch (e) {
        if ((e as Error).name === "AbortError") return;
      }
    }
    try {
      await navigator.clipboard.writeText(`${SHARE_TEXT}\n${SHARE_URL}`);
      setCopied(true);
    } catch {
      window.prompt("이 링크를 복사해 주세요", SHARE_URL);
    }
  }

  return (
    <div className="tipbox" style={{ marginTop: 14, display: "flex", gap: 12, alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
      <span>
        <b>축가 준비하는 친구가 있나요?</b> · 카카오톡으로 링크를 공유해 주세요.
      </span>
      <button type="button" className="btn fill" onClick={share}>
        {copied ? "링크를 복사했어요" : "카카오톡으로 공유하기"}
      </button>
    </div>
  );
}
