interface Props {
  className?: string;
}
export function Skeleton({ className = "" }: Props) {
  return <div className={`bg-card animate-pulse rounded ${className}`} />;
}
