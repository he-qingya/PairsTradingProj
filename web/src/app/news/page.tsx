import type { Metadata } from "next";
import View from "./view";

export const metadata: Metadata = { title: "News tracker (demo)" };
export default function Page() { return <View />; }
