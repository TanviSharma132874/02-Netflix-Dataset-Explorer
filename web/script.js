(() => {
  const MOVIE_COLOR = "#e50914";
  const TV_COLOR = "#6b7280";
  const GRID_COLOR = "rgba(255,255,255,0.08)";
  const TICK_COLOR = "#a1a9b8";
  const PAGE_SIZE = 25;

  let summaryData = null;
  let allTitles = null;
  let filteredTitles = [];
  let currentPage = 1;
  let chartsBuilt = false;
  let addYearChart = null;
  let titlesLoading = false;
  let lastFocusedEl = null;

  const $ = (id) => document.getElementById(id);

  function fmt(n) {
    return Number(n).toLocaleString("en-US");
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showError(msg) {
    const el = $("error-banner");
    el.textContent = msg;
    el.classList.remove("hidden");
  }

  // Accessible tabs
  function initTabs() {
    const buttons = Array.from(document.querySelectorAll(".tab-btn"));
    const panels = document.querySelectorAll(".tab-panel");

    function activateTab(btn) {
      const target = btn.dataset.tab;
      buttons.forEach((b) => {
        const active = b === btn;
        b.classList.toggle("active", active);
        b.setAttribute("aria-selected", String(active));
      });
      panels.forEach((p) => p.classList.toggle("active", p.id === `tab-${target}`));

      if (target === "insights" && summaryData && !chartsBuilt) {
        buildCharts(summaryData);
        chartsBuilt = true;
      }
      if (target === "explore" && !allTitles && !titlesLoading) {
        loadTitles();
      }
    }

    buttons.forEach((btn, idx) => {
      btn.addEventListener("click", () => activateTab(btn));
      btn.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") {
          const next = buttons[(idx + 1) % buttons.length];
          next.focus();
          activateTab(next);
        } else if (e.key === "ArrowLeft") {
          const prev = buttons[(idx - 1 + buttons.length) % buttons.length];
          prev.focus();
          activateTab(prev);
        }
      });
    });
  }

  // Overview & Limitations
  function renderOverview(data) {
    const k = data.kpis;
    $("kpi-grid").innerHTML = [
      { label: "Total titles", value: fmt(k.total_titles) },
      { label: "Movies", value: fmt(k.movies), delta: `${k.movie_pct}%` },
      { label: "TV Shows", value: fmt(k.tv_shows), delta: `${k.tv_pct}%` },
      { label: "Countries*", value: fmt(k.countries_known) },
      { label: "Genres", value: fmt(k.genres_unique) },
    ]
      .map(
        (item) => `
      <div class="kpi-card">
        <div class="kpi-label">${escapeHtml(item.label)}</div>
        <div class="kpi-value">${escapeHtml(item.value)}</div>
        ${item.delta ? `<div class="kpi-delta">${escapeHtml(item.delta)}</div>` : ""}
      </div>`
      )
      .join("");

    $("kpi-footnote").textContent = `*Excludes "Unknown". Release years span ${k.min_release_year}–${k.max_release_year}.`;

    const takeaways = [
      `<strong>Mostly movies:</strong> Movies make up <strong>${k.movie_pct}%</strong> (${fmt(k.movies)}) of the catalog, while TV shows make up <strong>${k.tv_pct}%</strong> (${fmt(k.tv_shows)}).`,
      `<strong>Top genre:</strong> <strong>${escapeHtml(k.top_genre)}</strong> appears on <strong>${fmt(k.top_genre_count)}</strong> unique titles.`,
      `<strong>Peak additions year:</strong> <strong>${k.peak_year}</strong> had the most titles added (${fmt(k.peak_year_count)}).`,
      `<strong>Top country:</strong> <strong>${escapeHtml(k.top_country)}</strong> is listed on <strong>${fmt(k.top_country_count)}</strong> titles.`,
      `<strong>Most common rating:</strong> <strong>${escapeHtml(k.top_rating)}</strong> (${fmt(k.top_rating_count)} titles).`,
      `<strong>Typical lengths:</strong> The median movie is <strong>${k.median_movie_min} minutes</strong> long, and <strong>${k.one_season_pct}%</strong> (${fmt(k.one_season_tv)}) of TV shows have just 1 season.`,
    ];
    $("takeaways-grid").innerHTML = takeaways
      .map((t) => `<div class="takeaway-item">${t}</div>`)
      .join("");

    $("limitations-list").innerHTML = [
      `<strong>Snapshot cutoff:</strong> <code>date_added</code> only covers <strong>${k.min_date_added}</strong> to <strong>${k.max_date_added}</strong>. Titles added after September 2021 are not in this dataset.`,
      `<strong>Missing dates:</strong> <strong>${fmt(k.null_date_added)}</strong> rows have missing <code>date_added</code> (so <code>year_added</code>, <code>month_added</code>, <code>month_name_added</code>, and <code>release_gap</code> are also missing for those rows).`,
      `<strong>Negative release gaps:</strong> <strong>${fmt(k.neg_release_gap)}</strong> rows have <code>release_gap &lt; 0</code> (<code>year_added</code> earlier than <code>release_year</code>). These come from the original data and were not removed.`,
      `<strong>Missing metadata:</strong> <strong>${fmt(k.unknown_director)}</strong> titles have <code>director = "Unknown"</code>, <strong>${fmt(k.unknown_cast)}</strong> have <code>cast = "Unknown"</code>, and <strong>${fmt(k.unknown_country)}</strong> have <code>country = "Unknown"</code>.`,
      `<strong>No ML model or ratings/viewership data:</strong> This dataset only contains catalog metadata, not user ratings, watch counts, or popularity scores.`,
      `<strong>Cast list omitted from web search JSON:</strong> To keep the website bundle smaller, <code>cast</code> is excluded from <code>web/data/titles.json</code>; the full cast remains in <code>data/netflix_cleaned.csv</code> and the Streamlit app.`,
    ]
      .map((item) => `<li>${item}</li>`)
      .join("");

    const g = data.release_gap;
    $("gap-table").innerHTML = `
      <table class="data-table compact">
        <thead>
          <tr><th scope="col">Type</th><th scope="col">Mean (yrs)</th><th scope="col">Median (yrs)</th><th scope="col">Max (yrs)</th></tr>
        </thead>
        <tbody>
          <tr><td>Movie</td><td>${g.Movie.mean}</td><td>${g.Movie.median}</td><td>${g.Movie.max}</td></tr>
          <tr><td>TV Show</td><td>${g["TV Show"].mean}</td><td>${g["TV Show"].median}</td><td>${g["TV Show"].max}</td></tr>
        </tbody>
      </table>`;
    $("gap-quirk").textContent = `Note: ${k.neg_release_gap} titles have a negative release gap (year_added < release_year). These were kept as-is from the source dataset.`;

    const f = data.filters;
    fillSelect("f-genre", f.genres, "All genres");
    fillSelect("f-country", f.countries, "All countries");
    fillSelect("f-rating", f.ratings, "All ratings");
    $("f-year-min").value = k.min_release_year;
    $("f-year-min").min = k.min_release_year;
    $("f-year-min").max = k.max_release_year;
    $("f-year-max").value = k.max_release_year;
    $("f-year-max").min = k.min_release_year;
    $("f-year-max").max = k.max_release_year;
  }

  function fillSelect(id, options, defaultLabel) {
    $(id).innerHTML =
      `<option value="">${escapeHtml(defaultLabel)}</option>` +
      options.map((v) => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join("");
  }

  // Heatmaps
  function heatColor(val, max, palette) {
    const ratio = max > 0 ? Math.min(1, val / max) : 0;
    const alpha = (0.08 + ratio * 0.78).toFixed(2);
    return palette === "blue"
      ? `rgba(59, 130, 246, ${alpha})`
      : `rgba(229, 9, 20, ${alpha})`;
  }

  function renderHeatmap(containerId, rowLabels, colLabels, matrix, suffix, palette) {
    const maxVal = Math.max(1, ...matrix.flat());
    const thead =
      "<thead><tr><th></th>" + colLabels.map((c) => `<th scope="col">${escapeHtml(c)}</th>`).join("") + "</tr></thead>";
    const tbody =
      "<tbody>" +
      matrix
        .map((row, ri) => {
          const cells = row
            .map((v) => {
              const bg = heatColor(v, maxVal, palette);
              const textCol = v / maxVal > 0.55 ? "#fff" : "#f3f4f6";
              return `<td style="background:${bg};color:${textCol}">${escapeHtml(v)}${suffix}</td>`;
            })
            .join("");
          return `<tr><th scope="row">${escapeHtml(rowLabels[ri])}</th>${cells}</tr>`;
        })
        .join("") +
      "</tbody>";
    $(containerId).innerHTML = `<table class="hm-table">${thead}${tbody}</table>`;
  }

  // Charts
  function baseOptions(stacked = false, horizontal = false) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: horizontal ? "y" : "x",
      plugins: { legend: { labels: { color: "#e5e7eb", boxWidth: 12 } } },
      scales: {
        x: {
          stacked,
          ticks: { color: TICK_COLOR },
          grid: { color: horizontal ? GRID_COLOR : "transparent" },
        },
        y: {
          stacked,
          beginAtZero: true,
          ticks: { color: TICK_COLOR },
          grid: { color: horizontal ? "transparent" : GRID_COLOR },
        },
      },
    };
  }

  function buildAddYearChart(data, style) {
    if (addYearChart) addYearChart.destroy();
    const ay = data.additions_by_year;
    const isBar = style === "bar";
    addYearChart = new Chart($("chart-add-year"), {
      type: isBar ? "bar" : "line",
      data: {
        labels: ay.years,
        datasets: [
          { label: "Movie", data: ay.movies, backgroundColor: MOVIE_COLOR, borderColor: MOVIE_COLOR, tension: 0.25, fill: false },
          { label: "TV Show", data: ay.tv_shows, backgroundColor: TV_COLOR, borderColor: TV_COLOR, tension: 0.25, fill: false },
        ],
      },
      options: baseOptions(isBar, false),
    });
  }

  function buildCharts(data) {
    if (typeof Chart === "undefined") {
      showError("Chart.js failed to load from the CDN. Check your internet connection and refresh the page.");
      return;
    }

    const k = data.kpis;

    new Chart($("chart-type-bar"), {
      type: "bar",
      data: {
        labels: ["Movie", "TV Show"],
        datasets: [{ label: "Titles", data: [k.movies, k.tv_shows], backgroundColor: [MOVIE_COLOR, TV_COLOR], borderRadius: 6 }],
      },
      options: { ...baseOptions(false, false), plugins: { legend: { display: false } } },
    });

    new Chart($("chart-type-pie"), {
      type: "doughnut",
      data: {
        labels: [`Movie (${k.movie_pct}%)`, `TV Show (${k.tv_pct}%)`],
        datasets: [{ data: [k.movies, k.tv_shows], backgroundColor: [MOVIE_COLOR, TV_COLOR], borderColor: "#141821", borderWidth: 2 }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { color: "#e5e7eb" } } },
      },
    });

    buildAddYearChart(data, "bar");
    document.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".seg-btn").forEach((b) => {
          b.classList.remove("active");
          b.setAttribute("aria-pressed", "false");
        });
        btn.classList.add("active");
        btn.setAttribute("aria-pressed", "true");
        buildAddYearChart(data, btn.dataset.addStyle);
      });
    });

    new Chart($("chart-add-month"), {
      type: "bar",
      data: {
        labels: data.additions_by_month.months,
        datasets: [{ label: "Titles Added", data: data.additions_by_month.counts, backgroundColor: MOVIE_COLOR, borderRadius: 4 }],
      },
      options: { ...baseOptions(false, false), plugins: { legend: { display: false } } },
    });

    new Chart($("chart-release-year"), {
      type: "bar",
      data: {
        labels: data.release_by_year.years,
        datasets: [
          { label: "Movie", data: data.release_by_year.movies, backgroundColor: MOVIE_COLOR },
          { label: "TV Show", data: data.release_by_year.tv_shows, backgroundColor: TV_COLOR },
        ],
      },
      options: baseOptions(true, false),
    });

    new Chart($("chart-decade-share"), {
      type: "bar",
      data: {
        labels: data.decade_share.decades,
        datasets: [
          { label: "Movie %", data: data.decade_share.movies, backgroundColor: MOVIE_COLOR },
          { label: "TV Show %", data: data.decade_share.tv_shows, backgroundColor: TV_COLOR },
        ],
      },
      options: {
        ...baseOptions(true, false),
        scales: {
          x: { stacked: true, ticks: { color: TICK_COLOR }, grid: { color: "transparent" } },
          y: { stacked: true, max: 100, ticks: { color: TICK_COLOR }, grid: { color: GRID_COLOR } },
        },
      },
    });

    new Chart($("chart-ratings"), {
      type: "bar",
      data: {
        labels: data.ratings.labels,
        datasets: [
          { label: "Movie", data: data.ratings.movies, backgroundColor: MOVIE_COLOR },
          { label: "TV Show", data: data.ratings.tv_shows, backgroundColor: TV_COLOR },
        ],
      },
      options: baseOptions(true, false),
    });

    const ratingMatrix = data.ratings.labels.map((_, i) => [data.ratings.share_movies[i], data.ratings.share_tv_shows[i]]);
    renderHeatmap("hm-ratings", data.ratings.labels, ["Movie", "TV Show"], ratingMatrix, "%", "blue");

    new Chart($("chart-genres"), {
      type: "bar",
      data: {
        labels: data.top_genres.labels,
        datasets: [{ label: "Unique Titles", data: data.top_genres.counts, backgroundColor: MOVIE_COLOR, borderRadius: 4 }],
      },
      options: { ...baseOptions(false, true), plugins: { legend: { display: false } } },
    });

    const genreTypeMatrix = data.top_genres.labels.map((_, i) => [data.top_genres.hm_type_movies[i], data.top_genres.hm_type_tv[i]]);
    renderHeatmap("hm-genre-type", data.top_genres.labels, ["Movie", "TV Show"], genreTypeMatrix, "", "red");
    renderHeatmap("hm-genre-decade", data.top_genres.labels, data.top_genres.decades, data.top_genres.hm_decade, "", "red");

    new Chart($("chart-countries"), {
      type: "bar",
      data: {
        labels: data.top_countries.labels,
        datasets: [{ label: "Unique Titles", data: data.top_countries.counts, backgroundColor: MOVIE_COLOR, borderRadius: 4 }],
      },
      options: { ...baseOptions(false, true), plugins: { legend: { display: false } } },
    });

    new Chart($("chart-country-type"), {
      type: "bar",
      data: {
        labels: data.top_countries.labels,
        datasets: [
          { label: "Movie", data: data.top_countries.movies, backgroundColor: MOVIE_COLOR },
          { label: "TV Show", data: data.top_countries.tv_shows, backgroundColor: TV_COLOR },
        ],
      },
      options: baseOptions(true, false),
    });

    new Chart($("chart-movie-dur"), {
      type: "bar",
      data: {
        labels: data.movie_duration_hist.labels,
        datasets: [{ label: "Movies", data: data.movie_duration_hist.counts, backgroundColor: MOVIE_COLOR, borderRadius: 4 }],
      },
      options: { ...baseOptions(false, false), plugins: { legend: { display: false } } },
    });

    new Chart($("chart-tv-seasons"), {
      type: "bar",
      data: {
        labels: data.tv_seasons.labels,
        datasets: [{ label: "TV Shows", data: data.tv_seasons.counts, backgroundColor: TV_COLOR, borderRadius: 4 }],
      },
      options: { ...baseOptions(false, false), plugins: { legend: { display: false } } },
    });

    new Chart($("chart-med-dur-decade"), {
      type: "line",
      data: {
        labels: data.median_movie_by_decade.decades,
        datasets: [{ label: "Median Minutes", data: data.median_movie_by_decade.medians, borderColor: MOVIE_COLOR, backgroundColor: MOVIE_COLOR, tension: 0.25, pointRadius: 4 }],
      },
      options: { ...baseOptions(false, false), plugins: { legend: { display: false } } },
    });
  }

  // Interactive Explorer (search titles, summaries, director + filters)
  async function loadTitles() {
    titlesLoading = true;
    $("explore-loading").classList.remove("hidden");
    try {
      const res = await fetch("data/titles.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      allTitles = await res.json();
      $("explore-loading").classList.add("hidden");
      applyFilters();
    } catch (err) {
      $("explore-loading").classList.add("hidden");
      showError(`Could not load catalog titles (data/titles.json): ${err.message}`);
    } finally {
      titlesLoading = false;
    }
  }

  function applyFilters() {
    if (!allTitles) return;
    const q = $("f-search").value.trim().toLowerCase();
    const typeVal = $("f-type").value;
    const genreVal = $("f-genre").value;
    const countryVal = $("f-country").value;
    const ratingVal = $("f-rating").value;
    const yMin = parseInt($("f-year-min").value, 10) || 0;
    const yMax = parseInt($("f-year-max").value, 10) || 9999;
    const sortVal = $("f-sort").value;

    filteredTitles = allTitles.filter((item) => {
      if (item.r < yMin || item.r > yMax) return false;
      if (typeVal !== "All" && item.y !== typeVal) return false;
      if (ratingVal && item.rt !== ratingVal) return false;
      if (genreVal && !item.g.split(",").map((s) => s.trim()).includes(genreVal)) return false;
      if (countryVal && !item.c.split(",").map((s) => s.trim()).includes(countryVal)) return false;
      if (q) {
        const hay = `${item.t} ${item.ds} ${item.dr}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    filteredTitles.sort((a, b) => {
      if (sortVal === "added_desc") return (b.da || "").localeCompare(a.da || "") || a.t.localeCompare(b.t);
      if (sortVal === "release_desc") return b.r - a.r || a.t.localeCompare(b.t);
      if (sortVal === "release_asc") return a.r - b.r || a.t.localeCompare(b.t);
      if (sortVal === "title_asc") return a.t.localeCompare(b.t);
      if (sortVal === "dur_desc") return (b.dv ?? -1) - (a.dv ?? -1) || a.t.localeCompare(b.t);
      return 0;
    });

    currentPage = 1;
    renderResults();
  }

  function renderResults() {
    if (filteredTitles.length === 0) {
      $("explore-empty").classList.remove("hidden");
      $("explore-results").classList.add("hidden");
      return;
    }
    $("explore-empty").classList.add("hidden");
    $("explore-results").classList.remove("hidden");

    const moviesCount = filteredTitles.filter((i) => i.y === "Movie").length;
    const tvCount = filteredTitles.length - moviesCount;
    $("explore-kpis").innerHTML = `
      <div class="kpi-card"><div class="kpi-label">Matching titles</div><div class="kpi-value">${fmt(filteredTitles.length)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Movies in selection</div><div class="kpi-value">${fmt(moviesCount)}</div></div>
      <div class="kpi-card"><div class="kpi-label">TV Shows in selection</div><div class="kpi-value">${fmt(tvCount)}</div></div>
    `;

    const totalPages = Math.ceil(filteredTitles.length / PAGE_SIZE);
    const start = (currentPage - 1) * PAGE_SIZE;
    const slice = filteredTitles.slice(start, start + PAGE_SIZE);

    $("page-info").textContent = `Showing ${fmt(start + 1)}–${fmt(start + slice.length)} of ${fmt(filteredTitles.length)} titles (page ${currentPage} of ${totalPages})`;
    $("btn-prev").disabled = currentPage <= 1;
    $("btn-next").disabled = currentPage >= totalPages;

    const tbody = $("results-tbody");
    tbody.innerHTML = slice
      .map(
        (item, idx) => `
      <tr class="clickable" tabindex="0" data-idx="${start + idx}">
        <td><strong>${escapeHtml(item.t)}</strong></td>
        <td><span class="badge ${item.y === "Movie" ? "movie" : "tv"}">${escapeHtml(item.y)}</span></td>
        <td>${item.r}</td>
        <td>${escapeHtml(item.rt)}</td>
        <td>${escapeHtml(item.d)}</td>
        <td>${escapeHtml(item.g)}</td>
        <td>${escapeHtml(item.c)}</td>
        <td>${escapeHtml(item.da || "Unknown")}</td>
      </tr>`
      )
      .join("");

    tbody.querySelectorAll("tr.clickable").forEach((tr) => {
      const open = () => openModal(filteredTitles[Number(tr.dataset.idx)], tr);
      tr.addEventListener("click", open);
      tr.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          open();
        }
      });
    });
  }

  function openModal(item, triggerEl) {
    if (!item) return;
    lastFocusedEl = triggerEl || document.activeElement;
    const badge = $("modal-type");
    badge.textContent = item.y;
    badge.className = `badge ${item.y === "Movie" ? "movie" : "tv"}`;
    $("modal-title").textContent = item.t;
    $("modal-meta").textContent = `Released ${item.r} · Rating: ${item.rt} · Duration: ${item.d} · Added: ${item.da || "Unknown"}`;
    $("modal-desc").textContent = item.ds;
    $("modal-genres").textContent = item.g;
    $("modal-country").textContent = item.c;
    $("modal-director").textContent = item.dr;
    $("detail-modal").classList.remove("hidden");
    $("modal-close").focus();
  }

  function closeModal() {
    $("detail-modal").classList.add("hidden");
    if (lastFocusedEl && typeof lastFocusedEl.focus === "function") {
      lastFocusedEl.focus();
    }
  }

  function downloadCsv() {
    if (!filteredTitles.length) return;
    const headers = ["title", "type", "release_year", "rating", "duration", "listed_in", "country", "date_added", "director", "description"];
    const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const rows = filteredTitles.map((i) =>
      [i.t, i.y, i.r, i.rt, i.d, i.g, i.c, i.da || "Unknown", i.dr, i.ds].map(esc).join(",")
    );
    const blob = new Blob([headers.join(",") + "\n" + rows.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "netflix_filtered.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function initExplorerEvents() {
    let debounceTimer = null;
    $("f-search").addEventListener("input", () => {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(applyFilters, 180);
    });
    ["f-type", "f-genre", "f-country", "f-rating", "f-year-min", "f-year-max", "f-sort"].forEach((id) => {
      $(id).addEventListener("change", applyFilters);
    });
    $("btn-reset").addEventListener("click", () => {
      $("f-search").value = "";
      $("f-type").value = "All";
      $("f-genre").value = "";
      $("f-country").value = "";
      $("f-rating").value = "";
      if (summaryData) {
        $("f-year-min").value = summaryData.kpis.min_release_year;
        $("f-year-max").value = summaryData.kpis.max_release_year;
      }
      $("f-sort").value = "added_desc";
      applyFilters();
    });
    $("btn-download").addEventListener("click", downloadCsv);
    $("btn-prev").addEventListener("click", () => {
      if (currentPage > 1) {
        currentPage -= 1;
        renderResults();
      }
    });
    $("btn-next").addEventListener("click", () => {
      const totalPages = Math.ceil(filteredTitles.length / PAGE_SIZE);
      if (currentPage < totalPages) {
        currentPage += 1;
        renderResults();
      }
    });
    $("modal-close").addEventListener("click", closeModal);
    $("modal-backdrop").addEventListener("click", closeModal);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !$("detail-modal").classList.contains("hidden")) {
        closeModal();
      }
    });
  }

  async function init() {
    initTabs();
    initExplorerEvents();
    try {
      const res = await fetch("data/summary.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      summaryData = await res.json();
      renderOverview(summaryData);
    } catch (err) {
      showError(
        `Could not load data/summary.json (${err.message}). If opening locally, run a local HTTP server (e.g. "python -m http.server 8000" inside web/) rather than double-clicking index.html.`
      );
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
