// prochuno.com on Cloudflare: www -> apex redirect, "/" -> index.html, everything else static assets.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === 'www.prochuno.com') {
      url.hostname = 'prochuno.com';
      return Response.redirect(url.toString(), 301);
    }
    if (url.pathname.endsWith('/')) {
      url.pathname += 'index.html';
      return env.ASSETS.fetch(new Request(url, request));
    }
    return env.ASSETS.fetch(request);
  },
};
