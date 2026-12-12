import type { Metadata } from "next";
import View from "./view";

export const metadata: Metadata = { title: "ETF universe map" };
export default function Page() { return <View />; }
