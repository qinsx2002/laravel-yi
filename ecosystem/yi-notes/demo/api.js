// 由演示构建显式选用此存储实现；原生应用继续使用自己的 HTTP API。
export { documents } from './demo-storage.js';
export { download } from './native-api.js';
