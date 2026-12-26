/** Markup shared by the pages. */
import { formatDate, formatNumber } from 'gtfs-zone-web-common/i18n/fmt';
import { feedDataUrl } from 'gtfs-zone-web-common/util/data-links';
import { escapeHtml } from 'gtfs-zone-web-common/util/escape-html';
import { CONFIG } from '../config';
import type { Conviction, CrimesDoc, FeedSummary, Ref } from '../data/crimes';
import { WRITE_UPS } from '../data/write-ups';
import { t } from '../i18n/messages';

export function crimeTitle(slug: string): string {
  return WRITE_UPS.get(slug)?.title ?? slug;
}

export function day(iso: string): string {
  return formatDate(new Date(`${iso.slice(0, 10)}T12:00:00Z`), {
    dateStyle: 'medium',
  });
}

export function count(value: number): string {
  return formatNumber(value);
}

export function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(to) - Date.parse(from)) / 86_400_000);
}

/**
 * The feed's name linking to its rap sheet, a small link to its globe.gtfs.zone
 * page beside it when it has one, and its place under it.
 */
export function feedCell(doc: CrimesDoc, feedId: string): string {
  const feed = doc.feeds[feedId];
  const name = escapeHtml(feed?.name ?? feedId);
  const sub = [feed?.subtitle, feed?.place].filter(Boolean).join(' - ');
  const site = feedUrl(feed);
  return (
    `<a href="/feed/${feedId}" class="link link-hover font-medium wrap-anywhere">${name}</a>` +
    (site
      ? ` <a href="${escapeHtml(site)}" target="_blank" rel="noopener noreferrer" class="link link-hover text-xs opacity-60 whitespace-nowrap">${t('feed.siteShort')}</a>`
      : '') +
    (sub
      ? `<div class="text-xs opacity-60 wrap-anywhere">${escapeHtml(sub)}</div>`
      : '')
  );
}

export function crimeBadge(slug: string): string {
  return `<a href="/crime/${slug}" class="badge badge-error badge-outline badge-sm whitespace-nowrap">${escapeHtml(crimeTitle(slug))}</a>`;
}

export function evidence(
  conviction: Conviction,
  feed: FeedSummary | undefined,
  open = false
): string {
  const summary = escapeHtml(conviction.summary ?? '');
  const editor = feed ? editorUrl(feed) : null;
  const details = (conviction.details ?? [])
    .map((line, i) => ({ line, refs: conviction.refs?.[i] ?? [] }))
    .filter(({ line }) => line !== conviction.summary);
  if (!details.length) {
    return `<span class="wrap-anywhere">${summary}</span>`;
  }
  return `<details${open ? ' open' : ''} class="wrap-anywhere"><summary class="cursor-pointer">${summary}</summary><ul class="list-disc list-inside text-sm opacity-80 mt-1">${details
    .map(({ line, refs }) => `<li>${linkRefs(line, refs, editor)}</li>`)
    .join('')}</ul></details>`;
}

/** The line escaped, each ref's text linking to its page in the editor. */
function linkRefs(line: string, refs: Ref[], editor: string | null): string {
  let html = '';
  let at = 0;
  for (const ref of refs) {
    const end = ref.at + ref.text.length;
    if (!editor || ref.at < at || line.slice(ref.at, end) !== ref.text) {
      continue;
    }
    const href = `${editor}&${ref.type}=${encodeURIComponent(ref.id)}`;
    html +=
      escapeHtml(line.slice(at, ref.at)) +
      `<a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer" class="link link-hover">${escapeHtml(ref.text)}</a>`;
    at = end;
  }
  return html + escapeHtml(line.slice(at));
}

/** The feed's page on timetable-sites, or null without a slug. */
export function feedUrl(feed?: FeedSummary): string | null {
  return feed?.slug
    ? `${CONFIG.GLOBE_BASE}${encodeURIComponent(feed.slug)}/`
    : null;
}

/** The editor needs a schedule and nothing else. Mirrors feed-list's app-links.ts. */
export function editorUrl(feed: FeedSummary): string | null {
  return feed.url
    ? `${CONFIG.EDITOR_BASE}/#load=${encodeURIComponent(feed.url)}`
    : null;
}

/**
 * The visualizer draws realtime against a schedule, so it needs both. An
 * endpoint of undeclared type takes the first empty slot. Mirrors
 * feed-list's app-links.ts.
 */
export function viewerUrl(feed: FeedSummary): string | null {
  const realtime = feed.realtime ?? {};
  if (!feed.url || !Object.keys(realtime).length) {
    return null;
  }
  const params = new URLSearchParams({ scheduled: feed.url });
  const slots = [
    ['vehicles', 'rt_vp'],
    ['trip_updates', 'rt_tu'],
    ['alerts', 'rt_al'],
  ] as const;
  for (const [role, key] of slots) {
    const url = realtime[role];
    if (url) {
      params.set(key, url);
    }
  }
  const empty = slots.find(([, key]) => !params.has(key));
  if (realtime.realtime && empty) {
    params.set(empty[1], realtime.realtime);
  }
  return `${CONFIG.VIEWER_BASE}/#${params.toString()}`;
}

/**
 * Buttons to the feed's globe.gtfs.zone page, the editor, with realtime the
 * visualizer, and its files in the data index. `feedId` is its catalog id.
 */
export function feedLinks(feedId: string, feed: FeedSummary): string {
  const links = [
    [feedUrl(feed), t('feed.site'), 'btn-primary'],
    [editorUrl(feed), t('feed.edit'), ''],
    [viewerUrl(feed), t('feed.viz'), ''],
    [feedDataUrl(feedId), t('feed.data'), ''],
  ] as const;
  return `<div class="flex flex-wrap gap-2 mt-3">${links
    .filter(([href]) => href)
    .map(
      ([href, label, style]) =>
        `<a href="${escapeHtml(href!)}" target="_blank" rel="noopener noreferrer" class="btn btn-sm ${style}">${escapeHtml(label)}</a>`
    )
    .join('')}</div>`;
}

export function pageHeader(title: string, lede?: string): string {
  return (
    `<h1 class="text-3xl font-bold wrap-break-word">${escapeHtml(title)}</h1>` +
    (lede ? `<p class="mt-2 opacity-80 max-w-3xl">${escapeHtml(lede)}</p>` : '')
  );
}
