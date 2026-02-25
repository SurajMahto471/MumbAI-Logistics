import * as React from "react";

export function Card(props: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      {...props}
      className={
        "rounded-xl border border-slate-800 bg-slate-900/70 p-4 shadow-sm " +
        (props.className ?? "")
      }
    />
  );
}

export function CardHeader(
  props: React.HTMLAttributes<HTMLDivElement>
) {
  return (
    <div
      {...props}
      className={"mb-2 flex items-center justify-between " + (props.className ?? "")}
    />
  );
}

export function CardTitle(
  props: React.HTMLAttributes<HTMLHeadingElement>
) {
  return (
    <h3
      {...props}
      className={"text-sm font-semibold tracking-tight " + (props.className ?? "")}
    />
  );
}

export function CardContent(
  props: React.HTMLAttributes<HTMLDivElement>
) {
  return <div {...props} className={"text-sm " + (props.className ?? "")} />;
}

