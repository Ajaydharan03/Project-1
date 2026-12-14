"use client";

import ClothingRailHero from "@/components/ui/product-rail-gallery";
import type { RailGarment } from "@/components/ui/product-rail-gallery";

export const RAIL_DEMO_ITEMS: RailGarment[] = [
  {
    id: "poplin-charcoal",
    name: "Tailored poplin shirt · Charcoal",
    kind: "shirt",
    color: "#222326",
    tag: "₹800",
    description: "Sharp jet-charcoal woven cotton poplin hung cleanly for evening and tailored pairings.",
    details: ["Cotton poplin", "Point collar", "Tonal buttons"],
    image: "/images/Gemini_Generated_Image_oyy1kpoyy1kpoyy1 (4).webp",
  },
  {
    id: "poplin-sky",
    name: "Tailored poplin shirt · Sky Blue",
    kind: "shirt",
    color: "#B4CBE2",
    tag: "₹800",
    description: "Crisp sky-blue cotton dress shirt built for weekday tailoring and warm mornings.",
    details: ["Breathable cotton", "Regular tailored fit", "Button cuff"],
    image: "/images/Gemini_Generated_Image_oyy1kpoyy1kpoyy1 (3).webp",
  },
  {
    id: "poplin-navy",
    name: "Tailored poplin shirt · Deep Navy",
    kind: "shirt",
    color: "#1E2A44",
    tag: "₹800",
    description: "Structured midnight navy shirt with matte placket buttons and clean drape.",
    details: ["Cotton poplin", "Formal / Party", "Easy-iron weave"],
    image: "/images/Gemini_Generated_Image_oyy1kpoyy1kpoyy1 (2).webp",
  },
  {
    id: "poplin-burgundy",
    name: "Tailored poplin shirt · Burgundy",
    kind: "shirt",
    color: "#5C232C",
    tag: "₹800",
    description: "Deep wine-burgundy long-sleeve shirt crafted for evening lounges and functions.",
    details: ["Combed cotton", "Tailored collar", "Tonal buttons"],
    image: "/images/Gemini_Generated_Image_oyy1kpoyy1kpoyy1.webp",
  },
  {
    id: "poplin-blush",
    name: "Tailored poplin shirt · Blush Pink",
    kind: "shirt",
    color: "#E8C5CF",
    tag: "₹800",
    description: "Soft rose-blush poplin shirt with light sheen for sunlit celebrations and daytime edits.",
    details: ["Lightweight poplin", "Resort / Functions", "Single cuff"],
    image: "/images/Gemini_Generated_Image_wt1hxdwt1hxdwt1h.webp",
  },
  {
    id: "poplin-slate",
    name: "Tailored poplin shirt · Slate Grey",
    kind: "shirt",
    color: "#4F5256",
    tag: "₹800",
    description: "Architectural slate-grey button-down with balanced structure under jackets or solo.",
    details: ["Long-staple cotton", "Structured placket", "All-season"],
    image: "/images/Gemini_Generated_Image_wt1hxdwt1hxdwt1h (1).webp",
  },
  {
    id: "poplin-lilac",
    name: "Tailored poplin shirt · Lilac",
    kind: "shirt",
    color: "#CABCD9",
    tag: "₹800",
    description: "Muted pastel lilac shirt offering clean colour contrast with charcoal or navy trousers.",
    details: ["Breathable weave", "Point collar", "Tailored cut"],
    image: "/images/Gemini_Generated_Image_wt1hxdwt1hxdwt1h (2).webp",
  },
  {
    id: "trouser-olive",
    name: "Tailored dress trousers · Olive",
    kind: "knit",
    color: "#4A4E3C",
    tag: "₹1,000",
    description: "Pressed deep olive tailored trousers with slanted side pockets and sharp crease.",
    details: ["Suiting blend", "Front crease", "Tapered leg"],
    image: "/images/Gemini_Generated_Image_b0fcyfb0fcyfb0fc.webp",
  },
  {
    id: "trouser-navy",
    name: "Tailored dress trousers · Navy",
    kind: "knit",
    color: "#222E46",
    tag: "₹1,000",
    description: "Classic deep navy trousers engineered to pair effortlessly with crisp light or dark shirts.",
    details: ["Tailored waist", "Clean crease", "Formal / Office"],
    image: "/images/Gemini_Generated_Image_b0fcyfb0fcyfb0fc1.webp",
  },
  {
    id: "trouser-charcoal",
    name: "Tailored dress trousers · Charcoal",
    kind: "knit",
    color: "#3F4143",
    tag: "₹1,000",
    description: "Neutral charcoal wool-feel trousers with structured belt loops and crisp ankle drape.",
    details: ["Crisp drape", "Formal / Functions", "Side pockets"],
    image: "/images/Gemini_Generated_Image_b0fcyfb0fcyfb0fc2.webp",
  },
  {
    id: "trouser-midnight",
    name: "Tailored dress trousers · Midnight",
    kind: "knit",
    color: "#181E2C",
    tag: "₹1,000",
    description: "After-hours dark midnight tailored trousers with minimalist front closure.",
    details: ["Evening tailoring", "Tapered leg", "Clean hem"],
    image: "/images/Gemini_Generated_Image_b0fcyfb0fcyfb0fc3.webp",
  },
  {
    id: "jeans-charcoal",
    name: "Straight jeans · Washed Charcoal",
    kind: "jacket",
    color: "#37393C",
    tag: "₹1,200",
    description: "Subtle whisker-washed charcoal wide-straight denim with tonal topstitching.",
    details: ["13 oz denim", "Straight leg", "Five-pocket"],
    image: "/images/Gemini_Generated_Image_e4er8re4er8re4er.webp",
  },
  {
    id: "jeans-indigo",
    name: "Straight jeans · Dark Indigo",
    kind: "jacket",
    color: "#1B243B",
    tag: "₹1,200",
    description: "Raw-look deep indigo straight-cut denim with antique copper rivets and contrast stitch.",
    details: ["13.5 oz denim", "Contrast stitch", "Relaxed straight"],
    image: "/images/Gemini_Generated_Image_e4er8re4er8re4er1.webp",
  },
  {
    id: "jeans-midwash",
    name: "Straight jeans · Vintage Blue",
    kind: "jacket",
    color: "#526D91",
    tag: "₹1,200",
    description: "Mid-wash vintage blue straight denim for casual layering and weekend looks.",
    details: ["Washed cotton denim", "Casual / Beach", "Straight cut"],
    image: "/images/Gemini_Generated_Image_e4er8re4er8re4er2.webp",
  },
];

export default function ClothingRailHeroDemo({ autoplay = true }: { autoplay?: boolean }) {
  return (
    <div data-rail-demo className="flex min-h-svh w-full items-center justify-center bg-background text-foreground">
      <ClothingRailHero
        items={RAIL_DEMO_ITEMS}
        hanger="none"
        eyebrow="New season · Fourteen pieces on the rail"
        heading="A clothing rail you can handle, right on the page."
        caption="Brush along the rail, slide a hanger, lift a piece to see the back."
        autoplay={autoplay}
        action={
          <button type="button" className="rounded-full bg-foreground px-5 py-2.5 text-sm font-medium text-background shadow-sm outline-none transition-[transform,box-shadow] hover:-translate-y-px hover:shadow-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background motion-reduce:transition-none">
            Shop the edit
          </button>
        }
      />
    </div>
  );
}
