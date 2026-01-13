"use client";

export interface StatusBadgeProps {
    variant?: "success" | "error" | "warning" | "info" | "neutral";
    size?: "sm" | "md";
    children: React.ReactNode;
    dot?: boolean;
}

const variants = {
    success: "bg-green-500/20 text-green-400 border-green-500/30",
    error: "bg-red-500/20 text-red-400 border-red-500/30",
    warning: "bg-yellow-500/20 text-yellow-400 border-yellow-500/30",
    info: "bg-blue-500/20 text-blue-400 border-blue-500/30",
    neutral: "bg-dark-700 text-dark-300 border-dark-600",
};

const sizes = {
    sm: "px-2 py-0.5 text-xs",
    md: "px-3 py-1 text-sm",
};

export function StatusBadge({
    variant = "neutral",
    size = "sm",
    children,
    dot = false,
}: StatusBadgeProps) {
    return (
        <span
            className={`
                inline-flex items-center gap-1.5
                rounded-full font-medium border
                ${variants[variant]}
                ${sizes[size]}
            `}
        >
            {dot && (
                <span
                    className={`
                        w-1.5 h-1.5 rounded-full
                        ${variant === "success" ? "bg-green-400" : ""}
                        ${variant === "error" ? "bg-red-400" : ""}
                        ${variant === "warning" ? "bg-yellow-400" : ""}
                        ${variant === "info" ? "bg-blue-400" : ""}
                        ${variant === "neutral" ? "bg-dark-400" : ""}
                    `}
                />
            )}
            {children}
        </span>
    );
}
