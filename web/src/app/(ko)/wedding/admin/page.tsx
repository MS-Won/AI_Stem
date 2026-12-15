import { redirect } from "next/navigation";

/** 축가 관리는 통합 관리 화면(/admin)의 Wedding 탭으로 옮겼다(대표 요청 2026-12-16). */
export default function WeddingAdminPage() {
  redirect("/admin?s=wedding");
}
