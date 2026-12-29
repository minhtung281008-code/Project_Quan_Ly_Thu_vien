export type SimulatorNodeId =
  | "sanh-chinh"
  | "cua-vao"
  | "khu-doc"
  | "cau-thang"
  | "tang-1"
  | "tang-2"
  | "tang-2-gallery";

export const VALID_SIMULATOR_NODES: ReadonlySet<string> = new Set<SimulatorNodeId>([
  "sanh-chinh",
  "cua-vao",
  "khu-doc",
  "cau-thang",
  "tang-1",
  "tang-2",
  "tang-2-gallery",
]);

export function isSimulatorNodeId(value: string | null | undefined): value is SimulatorNodeId {
  return typeof value === "string" && VALID_SIMULATOR_NODES.has(value);
}

export interface ShelfLocation {
  floor: string;
  shelf: string;
  zoneLabel: string;
  spotKey: string;
  nodeId: SimulatorNodeId;
}

const DEFAULT_SHELF_LOCATION: ShelfLocation = {
  floor: "Tầng trệt",
  shelf: "Sảnh chính · Kho học liệu",
  zoneLabel: "Sảnh chính",
  spotKey: "Kệ Bắc (Kệ D) · Tầng G",
  nodeId: "sanh-chinh",
};

const CATEGORY_SHELF_MAP: Record<string, ShelfLocation> = {
  "Nền tảng CNTT & Lập trình": {
    floor: "Tầng trệt",
    shelf: "Kệ Nam A · Nền tảng CNTT & Lập trình",
    zoneLabel: "Kệ Nam A",
    spotKey: "Kệ Nam A · Tầng G",
    nodeId: "khu-doc",
  },
  "Toán học & Thống kê Dữ liệu": {
    floor: "Tầng trệt",
    shelf: "Kệ Nam B · Toán & Thống kê Dữ liệu",
    zoneLabel: "Kệ Nam B",
    spotKey: "Kệ Nam B · Tầng G",
    nodeId: "khu-doc",
  },
  "Cơ sở dữ liệu & Kỹ thuật dữ liệu": {
    floor: "Tầng trệt",
    shelf: "Kệ Nam C · CSDL & Kỹ thuật dữ liệu",
    zoneLabel: "Kệ Nam C",
    spotKey: "Kệ Nam C · Tầng G",
    nodeId: "khu-doc",
  },
  "Kỹ năng, Đạo đức & Lý luận chính trị": {
    floor: "Tầng trệt",
    shelf: "Kệ Bắc (Kệ D) · Kỹ năng & Lý luận",
    zoneLabel: "Kệ Bắc · D",
    spotKey: "Kệ Bắc (Kệ D) · Tầng G",
    nodeId: "sanh-chinh",
  },
  "Học máy, Học sâu & Trí tuệ nhân tạo": {
    floor: "Tầng 1",
    shelf: "Khu AI · Học máy & Học sâu",
    zoneLabel: "Tầng 1 · AI",
    spotKey: "Khu AI · Tầng 1",
    nodeId: "tang-1",
  },
  "Dự án, Thực tập & Khởi nghiệp": {
    floor: "Tầng 2",
    shelf: "Kệ Dự án · Thực tập & Khởi nghiệp",
    zoneLabel: "Tầng 2 · Dự án",
    spotKey: "Kệ Dự án · Tầng 2",
    nodeId: "tang-2",
  },
};

export const LIBRARY_3D_ZONES: ReadonlyArray<{
  nodeId: SimulatorNodeId;
  label: string;
}> = [
  { nodeId: "sanh-chinh", label: "Sảnh chính" },
  { nodeId: "khu-doc", label: "Kệ Nam A–C" },
  { nodeId: "tang-1", label: "Tầng 1 · AI" },
  { nodeId: "tang-2", label: "Tầng 2 · Dự án" },
];

export function getShelfLocation(category?: string | null): ShelfLocation {
  if (!category) return DEFAULT_SHELF_LOCATION;
  return CATEGORY_SHELF_MAP[category] ?? DEFAULT_SHELF_LOCATION;
}
