import "@fontsource-variable/manrope";
import "./style.css";
import type { Metadata } from "next";
import type { ReactNode } from "react";
export const metadata: Metadata = {title: "ResumeAi — Your job match", description: "Discover your next role across Pakistan."};
export default function Layout({children}: {children: ReactNode}) {
  return <html lang="en"><body suppressHydrationWarning>{children}</body></html>;
}
