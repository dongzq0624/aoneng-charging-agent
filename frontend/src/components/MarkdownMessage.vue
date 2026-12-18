<script setup lang="ts">
import { computed, defineComponent, Fragment, h, type PropType, type VNode } from 'vue';

interface SourceReference {
  sourceId: string;
  number: number;
}

interface MarkdownBlock {
  type: 'heading' | 'paragraph' | 'quote' | 'list' | 'code' | 'table';
  level?: number;
  text?: string;
  ordered?: boolean;
  items?: string[];
  headers?: string[];
  rows?: string[][];
}

const props = withDefaults(
  defineProps<{
    content: string;
    sourceRefs?: SourceReference[];
    shouldHighlightBlock?: (text: string) => boolean;
  }>(),
  {
    sourceRefs: () => [],
  },
);

const emit = defineEmits<{
  (event: 'source-click', sourceId: string): void;
}>();

const blocks = computed(() => parseBlocks(props.content));

function handleSourceClick(sourceId: string) {
  emit('source-click', sourceId);
}

function paragraphClass(text?: string) {
  if (text && props.shouldHighlightBlock?.(text)) return 'is-highlighted';
  return undefined;
}

function headingTag(block: MarkdownBlock) {
  return `h${Math.min((block.level ?? 1) + 2, 6)}`;
}

const InlineNodes = defineComponent({
  name: 'InlineNodes',
  props: {
    text: { type: String, required: true },
    sourceRefs: {
      type: Array as PropType<SourceReference[]>,
      default: () => [],
    },
    handleSourceClick: {
      type: Function as PropType<(sourceId: string) => void>,
      default: undefined,
    },
  },
  setup(inlineProps) {
    return () =>
      h(
        Fragment,
        {},
        renderInlineNodes(
          inlineProps.text,
          inlineProps.sourceRefs ?? [],
          inlineProps.handleSourceClick,
        ),
      );
  },
});

function parseBlocks(markdown: string): MarkdownBlock[] {
  const lines = markdown.replace(/\r\n/g, '\n').split('\n');
  const result: MarkdownBlock[] = [];
  let paragraph: string[] = [];
  let list: { ordered: boolean; items: string[] } | null = null;
  let code: string[] | null = null;

  function flushParagraph() {
    if (paragraph.length === 0) return;
    result.push({ type: 'paragraph', text: paragraph.join('\n') });
    paragraph = [];
  }

  function flushList() {
    if (!list) return;
    result.push({ type: 'list', ordered: list.ordered, items: list.items });
    list = null;
  }

  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    if (line.trim().startsWith('```')) {
      flushParagraph();
      flushList();
      if (code) {
        result.push({ type: 'code', text: code.join('\n') });
        code = null;
      } else {
        code = [];
      }
      continue;
    }
    if (code) {
      code.push(line);
      continue;
    }

    if (!line.trim()) {
      flushParagraph();
      flushList();
      continue;
    }

    const table = parseTable(lines, index);
    if (table) {
      flushParagraph();
      flushList();
      result.push({ type: 'table', headers: table.headers, rows: table.rows });
      index = table.nextIndex - 1;
      continue;
    }

    const heading = /^(#{1,6})\s+(.+)$/.exec(line);
    if (heading) {
      flushParagraph();
      flushList();
      result.push({
        type: 'heading',
        level: heading[1].length,
        text: heading[2],
      });
      continue;
    }

    const unordered = /^\s*[-*]\s+(.+)$/.exec(line);
    const ordered = /^\s*\d+[.)]\s+(.+)$/.exec(line);
    if (unordered || ordered) {
      flushParagraph();
      const isOrdered = Boolean(ordered);
      if (!list || list.ordered !== isOrdered) {
        flushList();
        list = { ordered: isOrdered, items: [] };
      }
      list.items.push((unordered ?? ordered)?.[1] ?? '');
      continue;
    }

    const quote = /^\s*>\s?(.+)$/.exec(line);
    if (quote) {
      flushParagraph();
      flushList();
      result.push({ type: 'quote', text: quote[1] });
      continue;
    }

    flushList();
    paragraph.push(line);
  }

  if (code) result.push({ type: 'code', text: code.join('\n') });
  flushParagraph();
  flushList();
  return result;
}

function parseTable(lines: string[], startIndex: number) {
  const header = splitTableRow(lines[startIndex]);
  const separator = splitTableRow(lines[startIndex + 1] ?? '');
  if (!header || !separator || header.length === 0 || separator.length !== header.length) {
    return null;
  }
  if (!separator.every((cell) => /^:?-{3,}:?$/.test(cell.trim()))) {
    return null;
  }

  const rows: string[][] = [];
  let nextIndex = startIndex + 2;
  while (nextIndex < lines.length) {
    const row = splitTableRow(lines[nextIndex]);
    if (!row || row.length === 0) break;
    rows.push(row);
    nextIndex += 1;
  }
  return { headers: header, rows, nextIndex };
}

function splitTableRow(line: string): string[] | null {
  const trimmed = line.trim();
  if (!trimmed.includes('|')) return null;
  return trimmed
    .replace(/^\|/, '')
    .replace(/\|$/, '')
    .split('|')
    .map((cell) => cell.trim());
}

function renderInlineNodes(
  text: string,
  sourceRefs: SourceReference[] = [],
  onSourceClick?: (sourceId: string) => void,
): Array<VNode | string> {
  const nodes: Array<VNode | string> = [];
  const sourcePattern = sourceRefs.length
    ? sourceRefs.map((item) => escapeRegExp(item.sourceId)).join('|')
    : '';
  const pattern = new RegExp(
    `(\\[[^\\]]+\\]\\([^)]+\\)|\\*\\*[^*]+\\*\\*|\`[^\`]+\`${sourcePattern ? `|\\[?(?:${sourcePattern})\\]?` : ''})`,
    'g',
  );
  let lastIndex = 0;
  for (const match of text.matchAll(pattern)) {
    const matchIndex = match.index ?? 0;
    if (matchIndex > lastIndex) {
      nodes.push(text.slice(lastIndex, matchIndex));
    }
    const token = match[0];
    const link = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(token);
    if (link) {
      nodes.push(
        h(
          'a',
          {
            key: matchIndex,
            href: resolveDownloadUrl(link[2]),
            target: '_blank',
            rel: 'noreferrer',
          },
          resolveDownloadUrl(link[1]),
        ),
      );
    } else if (token.startsWith('**')) {
      nodes.push(
        h(
          'strong',
          { key: matchIndex },
          renderInlineNodes(token.slice(2, -2), sourceRefs, onSourceClick),
        ),
      );
    } else if (token.startsWith('`')) {
      nodes.push(h('code', { key: matchIndex }, token.slice(1, -1)));
    } else {
      const sourceId = token.replace(/^\[/, '').replace(/\]$/, '');
      const source = sourceRefs.find((item) => item.sourceId === sourceId);
      if (source) {
        nodes.push(
          h(
            'button',
            {
              key: matchIndex,
              class: 'source-citation',
              type: 'button',
              onClick: () => onSourceClick?.(source.sourceId),
            },
            `[${source.number}]`,
          ),
        );
      } else {
        nodes.push(token);
      }
    }
    lastIndex = matchIndex + token.length;
  }
  if (lastIndex < text.length) nodes.push(text.slice(lastIndex));
  return nodes;
}

function resolveDownloadUrl(content: string): string {
  return content;
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}
</script>

<template>
  <div class="markdown-message">
    <template v-for="(block, index) in blocks" :key="index">
      <component :is="headingTag(block)" v-if="block.type === 'heading'">
        <InlineNodes
          :text="block.text ?? ''"
          :source-refs="props.sourceRefs"
          :handle-source-click="handleSourceClick"
        />
      </component>
      <p v-else-if="block.type === 'paragraph'" :class="paragraphClass(block.text)">
        <InlineNodes
          :text="block.text ?? ''"
          :source-refs="props.sourceRefs"
          :handle-source-click="handleSourceClick"
        />
      </p>
      <blockquote v-else-if="block.type === 'quote'">
        <InlineNodes
          :text="block.text ?? ''"
          :source-refs="props.sourceRefs"
          :handle-source-click="handleSourceClick"
        />
      </blockquote>
      <ol v-else-if="block.type === 'list' && block.ordered">
        <li v-for="(item, itemIndex) in block.items ?? []" :key="`${index}-${itemIndex}`">
          <InlineNodes
            :text="item"
            :source-refs="props.sourceRefs"
            :handle-source-click="handleSourceClick"
          />
        </li>
      </ol>
      <ul v-else-if="block.type === 'list'">
        <li v-for="(item, itemIndex) in block.items ?? []" :key="`${index}-${itemIndex}`">
          <InlineNodes
            :text="item"
            :source-refs="props.sourceRefs"
            :handle-source-click="handleSourceClick"
          />
        </li>
      </ul>
      <pre v-else-if="block.type === 'code'"><code>{{ block.text }}</code></pre>
      <div v-else-if="block.type === 'table'" class="markdown-table-wrap">
        <table>
          <thead>
            <tr>
              <th v-for="(header, headerIndex) in block.headers ?? []" :key="`${index}-h-${headerIndex}`">
                <InlineNodes
                  :text="header"
                  :source-refs="props.sourceRefs"
                  :handle-source-click="handleSourceClick"
                />
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, rowIndex) in block.rows ?? []" :key="`${index}-r-${rowIndex}`">
              <td
                v-for="(_, cellIndex) in block.headers ?? []"
                :key="`${index}-r-${rowIndex}-${cellIndex}`"
              >
                <InlineNodes
                  :text="row[cellIndex] ?? ''"
                  :source-refs="props.sourceRefs"
                  :handle-source-click="handleSourceClick"
                />
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>
