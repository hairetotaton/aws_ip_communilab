const puppeteer = require('puppeteer');

const DEFAULT_LAUNCH_OPTIONS = {
  headless: 'new',
  args: [
    '--no-sandbox',
    '--disable-setuid-sandbox',
    '--disable-dev-shm-usage',
    '--disable-gpu',
    '--font-render-hinting=none'
  ]
};

if (process.env.PUPPETEER_EXECUTABLE_PATH) {
  DEFAULT_LAUNCH_OPTIONS.executablePath = process.env.PUPPETEER_EXECUTABLE_PATH;
}

async function generatePdfFromHtml(htmlContent) {
  if (!htmlContent) {
    throw new Error('PDF 생성에 사용할 HTML이 존재하지 않습니다.');
  }

  const viewportWidth = Number(process.env.REPORT_PDF_VIEWPORT_WIDTH || '1280');
  const viewportHeight = Number(process.env.REPORT_PDF_VIEWPORT_HEIGHT || '720');
  const scale = Number(process.env.REPORT_PDF_SCALE || '0.68');

  let browser;
  try {
    browser = await puppeteer.launch(DEFAULT_LAUNCH_OPTIONS);
    const page = await browser.newPage();
    await page.setViewport({
      width: viewportWidth,
      height: viewportHeight,
      deviceScaleFactor: 1
    });
    await page.setContent(htmlContent, { waitUntil: 'networkidle0' });
    await page.emulateMediaType('screen');

    const contentHeight = await page.evaluate(() => {
      const body = document.body;
      const html = document.documentElement;
      return Math.max(
        body.scrollHeight,
        body.offsetHeight,
        html.clientHeight,
        html.scrollHeight,
        html.offsetHeight
      );
    });

    const pageHeight = Math.max(contentHeight, viewportHeight);

    const pdfData = await page.pdf({
      printBackground: true,
      preferCSSPageSize: true,
      scale,
      width: `${viewportWidth}px`,
      height: `${pageHeight}px`,
      margin: { top: '0px', right: '0px', bottom: '0px', left: '0px' }
    });
    return Buffer.isBuffer(pdfData) ? pdfData : Buffer.from(pdfData);
  } finally {
    if (browser) {
      await browser.close();
    }
  }
}

module.exports = {
  generatePdfFromHtml
};
