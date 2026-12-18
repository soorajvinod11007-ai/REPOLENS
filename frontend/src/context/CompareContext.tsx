import React, { createContext, useContext, useState } from 'react';

interface CompareContextValue {
  selected: string[];
  toggleRepo: (fullName: string) => void;
  removeRepo: (fullName: string) => void;
  clear: () => void;
}

const CompareContext = createContext<CompareContextValue | null>(null);

export function CompareProvider({ children }: { children: React.ReactNode }) {
  const [selected, setSelected] = useState<string[]>([]);

  const toggleRepo = (fullName: string) => {
    setSelected((prev) => {
      if (prev.includes(fullName)) {
        return prev.filter((r) => r !== fullName);
      }
      if (prev.length >= 3) {
        return [...prev.slice(1), fullName];
      }
      return [...prev, fullName];
    });
  };

  const removeRepo = (fullName: string) => {
    setSelected((prev) => prev.filter((r) => r !== fullName));
  };

  const clear = () => setSelected([]);

  return (
    <CompareContext.Provider value={{ selected, toggleRepo, removeRepo, clear }}>
      {children}
    </CompareContext.Provider>
  );
}

export function useCompare() {
  const ctx = useContext(CompareContext);
  if (!ctx) throw new Error('useCompare must be used inside CompareProvider');
  return ctx;
}

