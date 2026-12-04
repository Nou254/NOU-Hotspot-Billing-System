/**
 * Toast — shared component and provider.
 *
 * Toasts are transient confirmations. The provider keeps them in a live region
 * so screen readers hear the message without a focus jump, and callers can
 * dismiss each message.
 */

'use client';

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
} from 'react';
import { cn } from '../../lib/cn';

type ToastTone = 'info' | 'success' | 'danger';
type ToastMessage = { id: number; message: string; tone: ToastTone };
type ToastApi = { push: (message: string, tone?: ToastTone) => void };

const ToastContext = createContext<ToastApi | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [messages, setMessages] = useState<ToastMessage[]>([]);

  const push = useCallback((message: string, tone: ToastTone = 'info') => {
    const id = Date.now() + Math.random();
    setMessages((current) => [...current, { id, message, tone }]);
    window.setTimeout(() => {
      setMessages((current) => current.filter((item) => item.id !== id));
    }, 5000);
  }, []);

  const api = useMemo(() => ({ push }), [push]);

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div className="nou-toasts" aria-live="polite" aria-atomic="false">
        {messages.map((item) => (
          <div
            key={item.id}
            className={cn('nou-toast', `nou-toast--${item.tone}`)}
            role="status"
          >
            <span>{item.message}</span>
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              aria-label="Dismiss notification"
              onClick={() =>
                setMessages((current) =>
                  current.filter((entry) => entry.id !== item.id),
                )
              }
            >
              ✕
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastApi {
  const api = useContext(ToastContext);
  if (!api) {
    throw new Error('useToast must be used inside ToastProvider');
  }
  return api;
}

export function Toast({
  message,
  tone = 'info',
  className,
}: {
  message: string;
  tone?: ToastTone;
  className?: string;
}) {
  return (
    <div className={cn('nou-toast', `nou-toast--${tone}`, className)} role="status">
      {message}
    </div>
  );
}
