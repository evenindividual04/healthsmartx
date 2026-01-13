"use client";

import Link from "next/link";

interface LogoProps {
    size?: "sm" | "md" | "lg";
    showText?: boolean;
    href?: string;
}

const sizes = {
    sm: { container: "w-8 h-8", icon: "w-4 h-4", text: "text-lg" },
    md: { container: "w-10 h-10", icon: "w-5 h-5", text: "text-xl" },
    lg: { container: "w-12 h-12", icon: "w-7 h-7", text: "text-2xl" },
};

function LogoIcon({ size = "md" }: { size?: "sm" | "md" | "lg" }) {
    return (
        <div
            className={`${sizes[size].container} rounded-xl bg-gradient-to-br from-primary-500 to-primary-700 flex items-center justify-center shadow-lg shadow-primary-500/30`}
        >
            <svg
                className={`${sizes[size].icon} text-white`}
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
            >
                <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                />
            </svg>
        </div>
    );
}

export function Logo({ size = "md", showText = true, href }: LogoProps) {
    const content = (
        <div className="flex items-center gap-3">
            <LogoIcon size={size} />
            {showText && (
                <span className={`${sizes[size].text} font-display font-bold gradient-text`}>
                    HealthSmart
                </span>
            )}
        </div>
    );

    if (href) {
        return (
            <Link href={href} className="flex items-center gap-3">
                {content}
            </Link>
        );
    }

    return content;
}
