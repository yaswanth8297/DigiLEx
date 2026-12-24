import { Outlet } from "react-router-dom";
import BottomNav from "../components/BottomNav.jsx";
import { ModuleShell } from "../components/ui/index.js";

export default function CitizenLayout() {
  return (
    <ModuleShell className="flex min-h-screen flex-col pb-24 lg:pb-12">
      <BottomNav />
      <main className="enter-rise mx-auto w-full max-w-public flex-1 px-4 py-6 sm:px-6 lg:py-8">
        <Outlet />
      </main>
    </ModuleShell>
  );
}
