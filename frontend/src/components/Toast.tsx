"use client";

import { createContext, useContext, useState, useCallback, ReactNode } from "react";

interface ToastMessage {
    id: string;
    type: "success" | "error" | "info" | "warning";
    message: string;
    duration?: number;
}

interface ToastContextType {
    toasts: ToastMessage[];
    addToast: (type: ToastMessage["type"], message: string, duration?: number) => void;
    removeToast: (id: string) => void;
}

const ToastContext = createContext<ToastContextType | null>(null);

export function useToast() {
    const context = useContext(ToastContext);
    if (!context) {
        throw new Error("useToast must be used within a ToastProvider");
    }
    return context;
}

export function ToastProvider({ children }: { children: ReactNode }) {
    const [toasts, setToasts] = useState<ToastMessage[]>([]);

    const addToast = useCallback(
        (type: ToastMessage["type"], message: string, duration = 4000) => {
            const id = Math.random().toString(36).substr(2, 9);
            setToasts((prev) => [...prev, { id, type, message, duration }]);

            if (duration > 0) {
                setTimeout(() => {
                    setToasts((prev) => prev.filter((t) => t.id !== id));
                }, duration);
            }
        },
        []
    );

    const removeToast = useCallback((id: string) => {
        setToasts((prev) => prev.filter((t) => t.id !== id));
    }, []);

    return (
        <ToastContext.Provider value={{ toasts, addToast, removeToast }}>
            {children}
            <ToastContainer toasts={toasts} removeToast={removeToast} />
        </ToastContext.Provider>
    );
}

function ToastContainer({
    toasts,
    removeToast,
}: {
    toasts: ToastMessage[];
    removeToast: (id: string) => void;
}) {
    if (toasts.length === 0) return null;

    return (
        <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-3">
            {toasts.map((toast) => (
                <Toast key={toast.id} toast={toast} onClose={() => removeToast(toast.id)} />
            ))}
        </div>
    );
}

const toastStyles = {
    success: "bg-green-500/10 border-green-500/30 text-green-400",
    error: "bg-red-500/10 border-red-500/30 text-red-400",
    warning: "bg-yellow-500/10 border-yellow-500/30 text-yellow-400",
    info: "bg-blue-500/10 border-blue-500/30 text-blue-400",
};

const toastIcons = {
    success: "✓",
    error: "✕",
    warning: "⚠",
    info: "ℹ",
};

export function Toast({
    toast,
    onClose,
}: {
    toast: ToastMessage;
    onClose: () => void;
}) {
    return (
        <div
            className={`
                flex items-center gap-3 px-4 py-3 rounded-lg border
                backdrop-blur-sm shadow-lg
                animate-slide-in-right min-w-[300px] max-w-md
                ${toastStyles[toast.type]}
            `}
        >
            <span className="text-lg">{toastIcons[toast.type]}</span>
            <p className="flex-1 text-sm">{toast.message}</p>
            <button
                onClick={onClose}
                className="text-current opacity-60 hover:opacity-100 transition-opacity"
            >
                ×
            </button>
        </div>
    );
}
