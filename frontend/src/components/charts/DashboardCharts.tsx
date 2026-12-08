"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, PieChart as PieChartIcon } from "lucide-react";
import type { StatsCategoryPoint, StatsDailyPoint } from "@/types/library";

const CATEGORY_COLORS = [
  "#5C1D13",
  "#37608F",
  "#003A32",
  "#8C5300",
  "#793327",
  "#1F6E4A",
  "#BA1A1A",
];

interface DashboardChartsProps {
  dailyTrends: StatsDailyPoint[];
  categories: StatsCategoryPoint[];
}

export function DashboardCharts({
  dailyTrends,
  categories,
}: DashboardChartsProps) {
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Borrow & Return Trend Bar Chart */}
      <section className="rounded-md border border-[#DAC1BD] bg-white p-5 sm:p-6 lg:col-span-7">
        <div className="mb-5 flex items-center justify-between gap-3">
          <div>
            <h2 className="font-headline text-xl font-bold text-[#2E1417]">
              Xu hướng Mượn / Trả sách
            </h2>
            <p className="mt-0.5 text-xs text-[#544340]">
              Thống kê số lượt mượn mới và lượt trả theo ngày
            </p>
          </div>
          <div
            className="flex h-10 w-10 items-center justify-center rounded-md bg-[#FFF0F0] text-[#5C1D13]"
            aria-hidden="true"
          >
            <BarChart3 className="h-5 w-5" />
          </div>
        </div>

        {dailyTrends.length === 0 ? (
          <div className="flex h-72 items-center justify-center rounded-md border border-dashed border-[#DAC1BD] bg-[#FFF8F7] text-sm text-[#544340]">
            Chưa có dữ liệu giao dịch mượn / trả để hiển thị biểu đồ.
          </div>
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={dailyTrends}
                margin={{ top: 8, right: 12, left: -12, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#FFE1E2" />
                <XAxis
                  dataKey="date"
                  tick={{ fill: "#544340", fontSize: 12 }}
                  axisLine={{ stroke: "#DAC1BD" }}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fill: "#544340", fontSize: 12 }}
                  axisLine={{ stroke: "#DAC1BD" }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#DAC1BD",
                    borderRadius: "8px",
                    fontSize: "12px",
                    color: "#2E1417",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "12px", paddingTop: "8px" }} />
                <Bar
                  dataKey="borrowed"
                  name="Lượt mượn"
                  fill="#5C1D13"
                  radius={[4, 4, 0, 0]}
                  maxBarSize={36}
                />
                <Bar
                  dataKey="returned"
                  name="Lượt trả"
                  fill="#37608F"
                  radius={[4, 4, 0, 0]}
                  maxBarSize={36}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>

      {/* Book Distribution by Category Donut Chart */}
      <section className="rounded-md border border-[#DAC1BD] bg-white p-5 sm:p-6 lg:col-span-5">
        <div className="mb-5 flex items-center justify-between gap-3">
          <div>
            <h2 className="font-headline text-xl font-bold text-[#2E1417]">
              Phân bố sách theo thể loại
            </h2>
            <p className="mt-0.5 text-xs text-[#544340]">
              Tỷ trọng đầu sách hiện có trong thư viện
            </p>
          </div>
          <div
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-orange-50 text-[#5C1D13]"
            aria-hidden="true"
          >
            <PieChartIcon className="h-5 w-5" />
          </div>
        </div>

        {categories.length === 0 ? (
          <div className="flex h-72 items-center justify-center rounded-xl border border-dashed border-[#DAC1BD] bg-[#FFF8F7] text-sm text-[#544340]">
            Chưa có dữ liệu thể loại sách.
          </div>
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categories}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="45%"
                  innerRadius={52}
                  outerRadius={86}
                  paddingAngle={3}
                >
                  {categories.map((entry, idx) => (
                    <Cell
                      key={entry.category}
                      fill={CATEGORY_COLORS[idx % CATEGORY_COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#DAC1BD",
                    borderRadius: "12px",
                    fontSize: "12px",
                    color: "#2E1417",
                  }}
                />
                <Legend
                  verticalAlign="bottom"
                  wrapperStyle={{ fontSize: "12px", paddingTop: "8px" }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
}
