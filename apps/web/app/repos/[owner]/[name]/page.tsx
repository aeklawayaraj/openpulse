import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { RepoDetailClient } from "@/components/repo/repo-detail-client";

interface RepoPageProps {
  params: Promise<{ owner: string; name: string }>;
}

function safeDecodeSegment(value: string): string | null {
  try {
    return decodeURIComponent(value);
  } catch {
    return null;
  }
}

export async function generateMetadata({ params }: RepoPageProps): Promise<Metadata> {
  const { owner, name } = await params;
  const decodedOwner = safeDecodeSegment(owner);
  const decodedName = safeDecodeSegment(name);
  if (!decodedOwner || !decodedName) {
    return { title: "Invalid repository" };
  }
  return {
    title: `${decodedOwner}/${decodedName}`,
    description: `Heuristic repository health report for ${decodedOwner}/${decodedName}.`,
  };
}

export default async function RepoPage({ params }: RepoPageProps) {
  const { owner, name } = await params;
  const decodedOwner = safeDecodeSegment(owner);
  const decodedName = safeDecodeSegment(name);
  if (!decodedOwner || !decodedName) {
    notFound();
  }
  return <RepoDetailClient owner={decodedOwner} name={decodedName} />;
}
