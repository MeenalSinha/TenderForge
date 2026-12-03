import React from 'react';

interface BrandLogoProps {
  collapsed?: boolean;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({ collapsed = false }) => {
  return (
    <div className="flex items-center gap-2.5">
      <div className="w-8 h-8 rounded-md bg-burgundy-700 flex items-center justify-center shrink-0">
        <svg
          viewBox="0 0 32 32"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="w-4.5 h-4.5"
          aria-hidden="true"
        >
          <path
            d="M8 10H24M16 10V23M10 16H21"
            stroke="#FAF9F6"
            strokeWidth="2.5"
            strokeLinecap="round"
          />
        </svg>
      </div>

      {!collapsed && (
        <div className="overflow-hidden">
          <div className="font-semibold text-sm text-ink-900 tracking-tight leading-tight">
            TenderForge
          </div>
          <div className="text-[11px] text-ink-500 tracking-tight truncate">
            Procurement Intelligence
          </div>
        </div>
      )}
    </div>
  );
};
