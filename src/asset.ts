/**
 * The address of a file in public/, wherever the site is served from. On GitHub Pages
 * the site lives under /Personal-Website/, so a path that starts at the domain's root
 * ('/models/room.glb') would miss; this puts the site's own base in front instead.
 */
export const asset = (path: string) => import.meta.env.BASE_URL + path.replace(/^\//, '')
