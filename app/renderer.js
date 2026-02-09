// renderer.js
import "./scripts/index.js";


async function loadLatestUpdate() {
  try {
    const res = await fetch(
      "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid=3708350&count=1"
    );
    const data = await res.json();
    const news = data.appnews.newsitems[0];

    const container = document.getElementById("update-box");
    container.innerHTML = ""; // clear placeholder

    if (!news) {
      // Fallback message
      container.innerHTML = `
        <p><strong>Latest Update:</strong> No official patch notes available.</p>
        <br>
        <p>You can check the <a href="https://steamdb.info/app/3708350/history/" id="steamdb-link">SteamDB history</a> for details.</p>
      `;
      document.getElementById("steamdb-link").onclick = e => {
        e.preventDefault();
        window.openExternal("https://steamdb.info/app/3708350/history/");
      };
      return;
    }

    // Extract bullet points
    const bulletPoints = news.contents
      .split("\n")
      .filter(line => line.trim().length > 0)
      .slice(0, 5);

    // Build HTML
    const titleP = document.createElement("p");
    titleP.innerHTML = `<strong>Latest Update:</strong> ${news.title}`;
    container.appendChild(titleP);

    if (bulletPoints.length > 0) {
      const ul = document.createElement("ul");
      bulletPoints.forEach(line => {
        const li = document.createElement("li");
        li.textContent = line.trim();
        ul.appendChild(li);
      });
      container.appendChild(ul);
    }

    const readMore = document.createElement("a");
    readMore.href = "#";
    readMore.textContent = "Read full patch notes";
    readMore.onclick = e => {
      e.preventDefault();
      window.openExternal(news.url);
    };
    container.appendChild(readMore);

  } catch (err) {
    console.error("Failed to load updates:", err);
  }
}

loadLatestUpdate();