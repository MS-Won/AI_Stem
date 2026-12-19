import { notFound } from "next/navigation";
import { WEDDING_GUIDES, weddingGuide, weddingGuideMetadata } from "@/lib/wedding-guides";
import { GuideArticle } from "../guide-view";

export function generateStaticParams() {
  return WEDDING_GUIDES.map((g) => ({ slug: g.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const g = weddingGuide((await params).slug);
  return g ? weddingGuideMetadata(g) : {};
}

export default async function Page({ params }: { params: Promise<{ slug: string }> }) {
  const g = weddingGuide((await params).slug);
  if (!g) notFound();
  return <GuideArticle g={g} />;
}
