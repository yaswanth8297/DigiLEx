export default function ModuleShell({ children, className = "" }) {
  return <div className={`min-h-screen w-full overflow-x-clip bg-page text-ink ${className}`}>{children}</div>;
}
