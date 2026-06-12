type SkeletonProps = {
  height?: number;
  width?: string;
  className?: string;
};

export function Skeleton({ height = 20, width = "100%", className = "" }: SkeletonProps) {
  return (
    <div
      className={`skeleton ${className}`}
      style={{ height, width }}
      aria-hidden
    />
  );
}

export function DashboardSkeleton() {
  return (
    <div className="pageContent">
      <div className="kpiGrid">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="card kpiCard">
            <Skeleton height={14} width="60%" />
            <Skeleton height={36} width="40%" className="skeleton--mt" />
          </div>
        ))}
      </div>
      <div className="contentGrid">
        {[1, 2, 3].map((i) => (
          <div key={i} className="card" style={{ padding: "1.25rem" }}>
            <Skeleton height={18} width="50%" />
            <Skeleton height={120} className="skeleton--mt" />
          </div>
        ))}
      </div>
    </div>
  );
}
