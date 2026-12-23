// Homepage "Latest" section: three cards showing the newest event, CorBrief issue and news post.
// Reads the same files as the Events and News pages (events/, corbrief/index.json, news/json/),
// so nothing extra needs updating when content is added.

(function () {
    const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
    const DAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];

    // "2026-12-01" -> Date at midday (avoids the date slipping a day in other time zones)
    function parseDate(value) {
        return new Date(`${value}T12:00:00`);
    }

    function formatDate(date) {
        return `${DAYS[date.getDay()]} ${date.getDate()} ${MONTHS[date.getMonth()]} ${date.getFullYear()}`;
    }

    // Plain text from a description that may contain HTML (e.g. a link), without running anything in it
    function plainText(value) {
        if (!value) return '';
        return new DOMParser().parseFromString(String(value), 'text/html').body.textContent.trim();
    }

    async function getJSON(url) {
        const response = await fetch(url);
        if (!response.ok) throw new Error(`${url}: ${response.status}`);
        return response.json();
    }

    async function loadList(indexUrl, key, folder) {
        const index = await getJSON(indexUrl);
        const items = await Promise.all((index[key] || []).map(name =>
            getJSON(`${folder}${name}`).catch(error => console.error(`Failed to load ${name}:`, error))
        ));
        return items.filter(Boolean);
    }

    function link(text, href, className, external) {
        const a = document.createElement('a');
        a.textContent = text;
        a.href = href;
        a.className = className;
        if (external) {
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
        }
        return a;
    }

    // Fill one card: kicker line (e.g. "NEXT EVENT · TUE 1 DEC 2026"), title, optional sub-line, text, links
    function fillCard(id, { kicker, title, subline, text, actions }) {
        const body = document.querySelector(`#${id} .latest-body`);
        if (!body) return;
        body.innerHTML = '';

        const k = document.createElement('div');
        k.className = 'latest-kicker';
        k.textContent = kicker;
        body.appendChild(k);

        const h = document.createElement('h3');
        h.textContent = title;
        body.appendChild(h);

        if (subline) {
            const s = document.createElement('p');
            s.className = 'latest-subline';
            s.textContent = subline;
            body.appendChild(s);
        }

        if (text) {
            const p = document.createElement('p');
            p.className = 'latest-text';
            p.textContent = text;
            body.appendChild(p);
        }

        const links = document.querySelector(`#${id} .latest-links`);
        links.prepend(...actions);
    }

    async function loadEvent() {
        const events = (await loadList('events/index.json', 'events', 'events/'))
            .filter(e => /^\d{4}-\d{2}-\d{2}$/.test(e.date || ''));
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        const upcoming = events.filter(e => parseDate(e.date) >= today).sort((a, b) => parseDate(a.date) - parseDate(b.date));
        const past = events.filter(e => parseDate(e.date) < today).sort((a, b) => parseDate(b.date) - parseDate(a.date));
        const event = upcoming[0] || past[0];
        if (!event) return;

        // Speaker line (e.g. "Prof. Sanjay Manohar (Oxford)"), unless it only repeats the title
        let speaker = plainText(event.speaker);
        const speakerCore = speaker.replace(/^[^:]*:\s*/, '').toLowerCase();
        if (!speakerCore || (event.title || '').toLowerCase().includes(speakerCore)) speaker = '';

        fillCard('latestEvent', {
            kicker: `${upcoming[0] ? 'Next event' : 'Latest event'} · ${formatDate(parseDate(event.date))}`,
            title: event.title,
            subline: speaker,
            text: plainText(event.description),
            actions: []
        });
    }

    async function loadCorBrief() {
        const data = await getJSON('corbrief/index.json');
        const issue = (data.issues || [])
            .filter(i => /^\d{4}-\d{2}-\d{2}$/.test(i.date || ''))
            .sort((a, b) => parseDate(b.date) - parseDate(a.date))[0];
        if (!issue) return;
        const date = parseDate(issue.date);

        fillCard('latestCorBrief', {
            kicker: `Latest issue · ${formatDate(date)}`,
            title: issue.title || `Week ${issue.week}, ${issue.term} Term ${date.getFullYear()}`,
            text: issue.summary,
            actions: [link('Read the issue (PDF) →', `assets/corbrief/${encodeURIComponent(issue.file)}`, 'latest-primary', true)]
        });
    }

    async function loadNews() {
        const news = (await loadList('news/json/index.json', 'news', 'news/json/'))
            .filter(n => /^\d{4}-\d{2}-\d{2}$/.test(n.date || ''))
            .sort((a, b) => parseDate(b.date) - parseDate(a.date));
        const item = news[0];
        if (!item) return;

        let href = null;
        if (item.readmore) href = `news/html/${item.readmore}`;
        else if (item.link && item.link !== '#' && item.link !== 'None') href = item.link;

        fillCard('latestNews', {
            kicker: `Latest news · ${formatDate(parseDate(item.date))}`,
            title: item.title,
            text: plainText(item.description),
            actions: href ? [link('Read more →', href, 'latest-primary', /^https?:/.test(href))] : []
        });
    }

    function start() {
        [loadEvent, loadCorBrief, loadNews].forEach(load =>
            load().catch(error => console.error('Latest section:', error))
        );
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', start);
    } else {
        start();
    }
})();
