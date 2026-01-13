"use client";

export interface SkeletonProps {
    className?: string;
    variant?: "text" | "circular" | "rectangular";
    width?: string | number;
    height?: string | number;
    lines?: number;
}

export function Skeleton({
    className = "",
    variant = "rectangular",
    width,
    height,
    lines = 1,
}: SkeletonProps) {
    const baseClasses = "animate-pulse bg-dark-700/50 rounded";

    const variantClasses = {
        text: "h-4 rounded",
        circular: "rounded-full",
        rectangular: "rounded-lg",
    };

    const style: React.CSSProperties = {
        width: width,
        height: height,
    };

    if (variant === "text" && lines > 1) {
        return (
            <div className={`space-y-2 ${className}`}>
                {Array.from({ length: lines }).map((_, i) => (
                    <div
                        key={i}
                        className={`${baseClasses} ${variantClasses.text}`}
                        style={{
                            width: i === lines - 1 ? "75%" : "100%",
                            height: height || "1rem",
                        }}
                    />
                ))}
            </div>
        );
    }

    return (
        <div
            className={`${baseClasses} ${variantClasses[variant]} ${className}`}
            style={style}
        />
    );
}

/**
 * Card skeleton for dashboard loading states
 */
export function CardSkeleton() {
    return (
        <div className="glass-card p-6 space-y-4">
            <div className="flex items-center justify-between">
                <Skeleton variant="text" width="40%" />
                <Skeleton variant="circular" width={40} height={40} />
            </div>
            <Skeleton variant="text" width="60%" height={32} />
            <Skeleton variant="text" width="80%" />
        </div>
    );
}

/**
 * Table row skeleton
 */
export function TableRowSkeleton({ columns = 4 }: { columns?: number }) {
    return (
        <div className="flex items-center gap-4 py-3">
            {Array.from({ length: columns }).map((_, i) => (
                <Skeleton
                    key={i}
                    variant="text"
                    className="flex-1"
                    height={16}
                />
            ))}
        </div>
    );
}
