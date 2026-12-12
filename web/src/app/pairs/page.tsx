import type { Metadata } from "next";
import { Suspense } from "react";
import View from "./view";

export const metadata: Metadata = { title: "Pair explorer" };
export default function Page() { return <Suspense><View /></Suspense>; }
