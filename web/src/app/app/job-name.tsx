"use client";

import { useEffect, useSyncExternalStore } from "react";
import { NAMES_KEY, displayName, loadNames, rememberNames, saveNames } from "@/lib/job-names";

const subscribe = () => () => {};
const snapshot = () => {
  try {
    return localStorage.getItem(NAMES_KEY);
  } catch {
    return null;
  }
};

/** 곡 이름: 서버 이름이 아직 있으면 이 브라우저에 기억해 두고, 24시간 뒤 지워졌으면 기억한 이름을 보여 준다. */
export function JobName({ id, name, className }: { id: string; name: string; className?: string }) {
  const raw = useSyncExternalStore(subscribe, snapshot, () => null);
  useEffect(() => {
    saveNames(rememberNames(loadNames(), [{ id, original_name: name }]));
  }, [id, name]);
  let stored: Record<string, string> = {};
  try {
    stored = raw ? JSON.parse(raw) : {};
  } catch {}
  return <span className={className}>{displayName(id, name, stored)}</span>;
}
