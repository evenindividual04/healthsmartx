import type { Metadata } from "next";
import "./globals.css";
import { ToastProvider } from "@/components/Toast";

export const metadata: Metadata = {
    title: "HealthSmart | Trust-Critical Healthcare Platform",
    description: "Consent-driven, region-aware healthcare data access with immutable audit ledger",
};

export default function RootLayout({
    children,
}: Readonly<{
    children: React.ReactNode;
}>) {
    return (
        <html lang="en" className="dark">
            <head>
                <link rel="preconnect" href="https://fonts.googleapis.com" />
                <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
                <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
            </head>
            <body className="min-h-screen bg-dark-950 text-dark-50 antialiased">
                {/* Animated background gradient */}
                <div className="fixed inset-0 -z-10 overflow-hidden">
                    <div className="absolute -top-1/2 -left-1/2 w-full h-full bg-gradient-to-br from-primary-900/20 via-transparent to-transparent rounded-full blur-3xl animate-pulse-slow" />
                    <div className="absolute -bottom-1/2 -right-1/2 w-full h-full bg-gradient-to-tl from-accent-900/10 via-transparent to-transparent rounded-full blur-3xl animate-pulse-slow" style={{ animationDelay: '1s' }} />
                </div>

                <ToastProvider>
                    {children}
                </ToastProvider>
            </body>
        </html>
    );
}

