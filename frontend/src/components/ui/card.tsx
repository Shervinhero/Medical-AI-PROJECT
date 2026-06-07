import { cn } from "@/lib/utils";

export default function Card({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div className={cn("glass rounded-3xl p-6 shadow-[0_0_0_1px_rgba(255,255,255,0.06)]", className)}>
      {children}
    </div>
  );
}

