import { renderOgImage } from "@/components/OgImage";

export const alt = "Ladida Lab — AI Voice Removal & Stem Recovery";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpengraphImage() {
  return renderOgImage(size);
}
