import { getModuleAccent } from "./theme.js";

export default function Tabs({ tabs = [], activeKey, onChange, module = "citizen", className = "" }) {
  const accent = getModuleAccent(module);

  return (
    <div
      role="tablist"
      className={`flex gap-1 overflow-x-auto border-b border-line ${className}`}
    >
      {tabs.map((tab) => {
        const active = tab.key === activeKey;
        return (
          <button
            key={tab.key}
            role="tab"
            type="button"
            aria-selected={active}
            onClick={() => onChange?.(tab.key)}
            className={`min-h-[48px] shrink-0 whitespace-nowrap border-b-2 px-4 text-sm font-medium transition-colors duration-150 ${accent.focus} ${
              active
                ? accent.tabActive
                : "border-transparent text-ink-2 hover:border-line-strong hover:text-ink"
            }`}
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}
