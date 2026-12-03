import React, { createContext, useCallback, useContext, useState } from 'react';

export interface ToastItem {
  id: string;
  title: string;
  severity: 'info' | 'success' | 'warning' | 'error';
}

interface ToastContextValue {
  pushToast: (title: string, severity?: ToastItem['severity']) => void;
}

const ToastContext = createContext<ToastContextValue>({ pushToast: () => {} });

export const useToast = () => useContext(ToastContext);

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const pushToast = useCallback((title: string, severity: ToastItem['severity'] = 'info') => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev, { id, title, severity }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  }, []);

  return (
    <ToastContext.Provider value={{ pushToast }}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 space-y-2 max-w-sm">
        {toasts.map((t) => (
          <div
            key={t.id}
            className="px-4 py-2.5 rounded-xl bg-navy-900 border border-navy-700 text-xs text-white shadow-lg"
          >
            {t.title}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};
