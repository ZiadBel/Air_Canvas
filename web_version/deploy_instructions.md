# Deployment Instructions - Air Canvas Web Pro

To make your web app accessible via a link for anyone to try, follow these simple steps:

### Option 1: GitHub Pages (Easiest & Free)
1. Create a new repository on GitHub.
2. Upload the contents of the `web_version` folder (`index.html`, `style.css`, `main.js`).
3. Go to **Settings** > **Pages**.
4. Select the branch and click **Save**.
5. Your site will be live at `https://<your-username>.github.io/<repo-name>/`.

### Option 2: Vercel (Professional & Free)
1. Drag and drop the `web_version` folder into the [Vercel Dashboard](https://vercel.com/import/project).
2. It will automatically deploy and give you a public link (e.g., `air-canvas.vercel.app`).

### Option 3: Local Testing
If you want to run it locally first:
1. Open your terminal in the `web_version` directory.
2. Run: `npx serve .` (or just open `index.html` in your browser).

---

> [!NOTE]
> Ensure you allow camera permissions in your browser for the hand tracking to work!
