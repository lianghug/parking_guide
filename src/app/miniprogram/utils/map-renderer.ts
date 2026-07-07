// 地图绘制函数集 — 首页和导航页共用
export function drawRegions(ctx: any, regions: any[], scale: number, ox: number, oy: number) {
  if (!regions) return;
  regions.forEach((r: any) => {
    ctx.beginPath();
    r.polygon.forEach((p: number[], i: number) => {
      const x = p[0] * scale + ox;
      const y = p[1] * scale + oy;
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    });
    ctx.closePath();
    ctx.fillStyle = "rgba(22,93,255,0.08)";
    ctx.fill();
    ctx.strokeStyle = "#165DFF";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    if (r.region) {
      const xs = r.polygon.map((p: number[]) => p[0]);
      const ys = r.polygon.map((p: number[]) => p[1]);
      const cx = ((Math.min(...xs) + Math.max(...xs)) / 2) * scale + ox;
      const cy = ((Math.min(...ys) + Math.max(...ys)) / 2) * scale + oy;
      ctx.fillStyle = "#165DFF";
      ctx.font = "13px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(r.region, cx, cy);
    }
  });
}

export function drawRoads(ctx: any, nodes: any[], scale: number, ox: number, oy: number) {
  if (!nodes) return;
  nodes.forEach((n: any) => {
    (n.edges || []).forEach((e: any) => {
      const to = nodes.find((item: any) => item.id === e.to);
      if (!to) return;
      ctx.beginPath();
      ctx.moveTo(n.x * scale + ox, n.y * scale + oy);
      ctx.lineTo(to.x * scale + ox, to.y * scale + oy);
      ctx.strokeStyle = "#66CCFF";
      ctx.lineWidth = 1.5;
      ctx.stroke();
    });
  });
}

export function drawNodes(ctx: any, nodes: any[], scale: number, ox: number, oy: number) {
  if (!nodes) return;
  nodes.forEach((n: any) => {
    const x = n.x * scale + ox;
    const y = n.y * scale + oy;
    ctx.beginPath();
    ctx.arc(x, y, 5, 0, Math.PI * 2);
    let color = "#999";
    if (n.type === "entry") color = "#00B42A";
    else if (n.type === "exit") color = "#F53F3F";
    else if (n.type === "turn") color = "#FF7D00";
    ctx.fillStyle = color;
    ctx.fill();
  });
}

export function drawSlots(ctx: any, slots: any[], scale: number, ox: number, oy: number, highlightId?: string) {
  if (!slots) return;
  slots.forEach((slot: any) => {
    const polygon = slot.polygon;
    const slot_id = slot.slot_id;
    const occupied = slot.occupied;
    if (!polygon || !polygon.length) return;
    const isTarget = slot_id === highlightId;

    ctx.beginPath();
    polygon.forEach((point: number[], index: number) => {
      const x = point[0] * scale + ox;
      const y = point[1] * scale + oy;
      index ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    });
    ctx.closePath();

    ctx.fillStyle = isTarget
      ? "rgba(255,255,0,0.4)"
      : occupied
      ? "rgba(245,63,63,0.15)"
      : "rgba(0,180,42,0.15)";
    ctx.fill();
    ctx.strokeStyle = isTarget ? "#FFD600" : occupied ? "#F53F3F" : "#00B42A";
    ctx.lineWidth = 1.5;
    ctx.stroke();
  });
}

export function drawPath(ctx: any, navData: any, scale: number, ox: number, oy: number, animOffset: number = 0) {
  const path = navData.path;
  const endPoint = navData.end_point;
  if (!path || !path.length) return;

  ctx.save();

  ctx.shadowColor = "#00B42A";
  ctx.shadowBlur = 8;
  ctx.beginPath();
  ctx.strokeStyle = "#00B42A";
  ctx.lineWidth = 4;
  path.forEach((point: any, i: number) => {
    const x = point.x * scale + ox;
    const y = point.y * scale + oy;
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  });
  ctx.stroke();
  ctx.shadowBlur = 0;

  if (endPoint) {
    const last = path[path.length - 1];
    ctx.beginPath();
    ctx.setLineDash([6, 6]);
    ctx.strokeStyle = "#00B42A";
    ctx.moveTo(last.x * scale + ox, last.y * scale + oy);
    ctx.lineTo(endPoint.x * scale + ox, endPoint.y * scale + oy);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  for (let i = 0; i < path.length - 1; i++) {
    const p1 = path[i], p2 = path[i + 1];
    const x1 = p1.x * scale + ox, y1 = p1.y * scale + oy;
    const x2 = p2.x * scale + ox, y2 = p2.y * scale + oy;
    const dx = x2 - x1, dy = y2 - y1;
    const len = Math.hypot(dx, dy);
    const step = 40;
    for (let d = animOffset % step; d < len; d += step) {
      const t = d / len;
      drawArrow(ctx, x1 + dx * t, y1 + dy * t, Math.atan2(dy, dx));
    }
  }

  if (path.length > 0) {
    const start = path[0];
    drawPoint(ctx, start.x * scale + ox, start.y * scale + oy, "#00B42A");
  }
  if (endPoint) {
    drawPoint(ctx, endPoint.x * scale + ox, endPoint.y * scale + oy, "#F53F3F");
  }

  ctx.restore();
}

function drawArrow(ctx: any, x: number, y: number, angle: number) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(-6, -3);
  ctx.lineTo(-6, 3);
  ctx.closePath();
  ctx.fillStyle = "#00B42A";
  ctx.fill();
  ctx.restore();
}

function drawPoint(ctx: any, x: number, y: number, color: string) {
  ctx.beginPath();
  ctx.arc(x, y, 6, 0, Math.PI * 2);
  ctx.fillStyle = color;
  ctx.fill();
}
