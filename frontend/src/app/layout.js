import "@fontsource-variable/inter";
import "./globals.css";
import "./job-home.css";
import { AppShell } from "@/components/layout/app-shell";
import { WorkspaceProvider } from "@/components/shared/workspace-provider";
import { Toaster } from "@/components/ui/sonner";

export const metadata = {
  title: { default: "RolePilot — Career workspace", template: "%s | RolePilot" },
  description: "Resume analysis and job discovery for candidates in Pakistan.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      {/* Extensions such as ColorZilla can add attributes before React hydrates. */}
      <body suppressHydrationWarning>
        <WorkspaceProvider>
          <AppShell>{children}</AppShell>
          <Toaster position="bottom-right" />
        </WorkspaceProvider>
      </body>
    </html>
  );
}
