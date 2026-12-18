import type { AdditionalInfo, ChargerModel, DocSource, FaultTicket, Station } from './types';

export function normalizeAdditionalInfo(raw: unknown): AdditionalInfo[] {
  if (!raw) return [];
  if (Array.isArray(raw)) {
    return raw.flatMap((item) => normalizeItem(item));
  }
  return normalizeItem(raw);
}

function normalizeItem(raw: unknown): AdditionalInfo[] {
  if (!raw || typeof raw !== 'object') return [];
  const record = raw as Record<string, unknown>;
  switch (record.type) {
    case 'doc_sources': {
      const sources = normalizeObjects<DocSource>(record.sources).map((item) => ({
        ...item,
        source_id: String(item.source_id ?? ''),
      })).filter((item) => item.source_id);
      return sources.length ? [{ type: 'doc_sources', title: textOf(record.title), sources }] : [];
    }
    case 'charger_models': {
      const models = normalizeObjects<ChargerModel>(record.models);
      return models.length
        ? [{ type: 'charger_models', title: textOf(record.title) || '推荐型号', models }]
        : [];
    }
    case 'stations': {
      const stations = normalizeObjects<Station>(record.stations);
      return stations.length
        ? [{ type: 'stations', title: textOf(record.title) || '充电站', stations }]
        : [];
    }
    case 'tickets': {
      const tickets = normalizeObjects<FaultTicket>(record.tickets);
      return tickets.length
        ? [{ type: 'tickets', title: textOf(record.title) || '报修工单', tickets }]
        : [];
    }
    default:
      return [];
  }
}

function normalizeObjects<T>(raw: unknown): T[] {
  if (!Array.isArray(raw)) return [];
  return raw.filter((item): item is T => Boolean(item) && typeof item === 'object');
}

function textOf(value: unknown): string {
  if (value === null || value === undefined) return '';
  return String(value);
}

export function attachInfoToLastAssistantMessage<T extends { role: string; additionalInfo?: AdditionalInfo[] }>(
  messages: T[],
  info: AdditionalInfo[],
): T[] {
  if (info.length === 0) return messages;
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    if (messages[index].role === 'assistant') {
      const next = [...messages];
      next[index] = {
        ...messages[index],
        additionalInfo: [...(messages[index].additionalInfo ?? []), ...info],
      };
      return next;
    }
  }
  return messages;
}
