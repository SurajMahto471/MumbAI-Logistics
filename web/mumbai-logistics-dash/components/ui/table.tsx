import * as React from "react";

export function Table(props: React.HTMLAttributes<HTMLTableElement>) {
  return (
    <table
      {...props}
      className={
        "w-full border-collapse text-sm " + (props.className ?? "")
      }
    />
  );
}

export function TableHead(props: React.HTMLAttributes<HTMLTableSectionElement>) {
  return (
    <thead
      {...props}
      className={"bg-slate-900/70 text-xs uppercase text-slate-400 " + (props.className ?? "")}
    />
  );
}

export function TableBody(props: React.HTMLAttributes<HTMLTableSectionElement>) {
  return (
    <tbody
      {...props}
      className={"divide-y divide-slate-800 " + (props.className ?? "")}
    />
  );
}

export function TableRow(props: React.HTMLAttributes<HTMLTableRowElement>) {
  return (
    <tr
      {...props}
      className={
        "hover:bg-slate-900/60 transition-colors " + (props.className ?? "")
      }
    />
  );
}

export function TableCell(props: React.HTMLAttributes<HTMLTableCellElement>) {
  return (
    <td
      {...props}
      className={"px-3 py-2 align-middle " + (props.className ?? "")}
    />
  );
}

export function TableHeaderCell(
  props: React.HTMLAttributes<HTMLTableCellElement>
) {
  return (
    <th
      {...props}
      className={"px-3 py-2 text-left font-medium " + (props.className ?? "")}
    />
  );
}

