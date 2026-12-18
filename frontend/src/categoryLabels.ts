export const CATEGORY_LABELS: Record<string, string> = {
  交流桩: '交流桩',
  直流桩: '直流桩',
  大功率柔性群充: '大功率柔性群充',
  智慧储充系统: '智慧储充系统',
};

export const CHARGER_STATUS_LABELS: Record<string, string> = {
  idle: '空闲',
  charging: '充电中',
  fault: '故障',
  offline: '离线',
};

export const TICKET_STATUS_LABELS: Record<string, string> = {
  submitted: '已提交',
  processing: '处理中',
  resolved: '已解决',
  closed: '已关闭',
};

export const PERIOD_LABELS: Record<string, string> = {
  peak: '峰段',
  flat: '平段',
  valley: '谷段',
};

export function formatCategoryLabel(value: unknown): string {
  if (value === null || value === undefined) return '充电桩';
  const key = String(value);
  return CATEGORY_LABELS[key] ?? key;
}

export function formatChargerStatus(value: unknown): string {
  const key = String(value ?? '');
  return CHARGER_STATUS_LABELS[key] ?? key ?? '未知';
}

export function formatTicketStatus(value: unknown): string {
  const key = String(value ?? '');
  return TICKET_STATUS_LABELS[key] ?? key ?? '未知';
}

export function formatPeriodLabel(value: unknown): string {
  const key = String(value ?? '');
  return PERIOD_LABELS[key] ?? key;
}
