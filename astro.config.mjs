// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import news from './src/data/news.json' with { type: 'json' };
import people from './src/data/people.json' with { type: 'json' };

// Keep links to the old Squarespace site working
const redirects = {
  '/nmdar-symp': '/events/nmdar-symposium-2025/',
  '/news-posts': '/news/',
  '/people-posts': '/people/',
};
for (const n of news) redirects[`/news-posts/${n.slug}`] = `/news/${n.slug}/`;
for (const p of people) redirects[p.oldUrl] = `/people/${p.slug}/`;

export default defineConfig({
  site: 'https://braincircuitsbehaviorlab.github.io',
  integrations: [sitemap()],
  redirects,
});
