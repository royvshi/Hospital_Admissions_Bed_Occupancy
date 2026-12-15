export function assetUrl(path) {
  if (typeof window !== 'undefined' && window.__INLINE_ASSETS__ && window.__INLINE_ASSETS__[path]) {
    return window.__INLINE_ASSETS__[path];
  }
  return path;
}
