import type { Metadata } from "next";
import { Navbar } from "@/components/layout/Navbar";

export const metadata: Metadata = {
  title: "Mô phỏng 3D — Thư Viện Số",
  description:
    "Khám phá không gian 3 tầng Thư viện FPT HCMC trực quan 3D với quản lý, thủ thư và sinh viên tương tác trực tiếp.",
};

interface SimulatorPageProps {
  searchParams: Promise<{ node?: string }>;
}

const VALID_NODES = new Set([
  "sanh-chinh",
  "cua-vao",
  "khu-doc",
  "cau-thang",
  "tang-1",
  "tang-2",
  "tang-2-gallery",
]);

export default async function SimulatorPage({
  searchParams,
}: SimulatorPageProps) {
  const params = await searchParams;
  const nodeParam =
    params.node && VALID_NODES.has(params.node) ? params.node : "";
  const iframeSrc = nodeParam
    ? `/simulator-3d.html?node=${encodeURIComponent(nodeParam)}`
    : "/simulator-3d.html";

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-[#16181c]">
      <Navbar />
      <main className="relative flex-1 overflow-hidden">
        <iframe
          src={iframeSrc}
          title="Mô phỏng 3D Thư Viện FPT HCMC"
          sandbox="allow-scripts allow-pointer-lock"
          className="h-full w-full border-0"
          allow="fullscreen"
          allowFullScreen
        />
      </main>
    </div>
  );
}
