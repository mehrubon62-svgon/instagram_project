interface Props {
  className?: string;
}
export function Skeleton({ className = "" }: Props) {
  return <div className={`shimmer rounded ${className}`} />;
}
