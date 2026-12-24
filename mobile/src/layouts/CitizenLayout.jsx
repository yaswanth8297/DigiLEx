import { Outlet } from "react-router-dom";
import BottomNav from "../components/BottomNav.jsx";

export default function CitizenLayout() {
  return (
    <div className="min-h-screen bg-page pb-24 lg:pb-10 lg:pl-[248px]">
      <main className="enter-rise mx-auto w-full max-w-5xl px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
        <Outlet />
      </main>
      <BottomNav />
    </div>
  );
}
