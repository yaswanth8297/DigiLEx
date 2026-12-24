export default function ModuleShell({ children, className = "" }) {
  return <div className={`min-h-screen bg-page text-ink ${className}`}>{children}</div>;
}
