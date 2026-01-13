"use client";

import { ReactNode } from "react";

export interface GlassCardProps {
    children: ReactNode;
    className?: string;
    hover?: boolean;
    padding?: "none" | "sm" | "md" | "lg";
    animate?: "fade-in" | "slide-up" | "slide-in-right" | "none";
    animationDelay?: string;
}

const paddingSizes = {
    none: "",
    sm: "p-4",
    md: "p-6",
    lg: "p-8",
};

export function GlassCard({
    children,
    className = "",
    hover = false,
    padding = "md",
    animate = "none",
    animationDelay,
}: GlassCardProps) {
    return (
        <div
            className={`
                glass-card
                ${paddingSizes[padding]}
                ${hover ? "consent-card" : ""}
                ${animate !== "none" ? `animate-${animate}` : ""}
                ${className}
            `}
            style={animationDelay ? { animationDelay } : undefined}
        >
            {children}
        </div>
    );
}
