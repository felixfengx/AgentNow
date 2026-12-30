// shadcn/ui 的 cn()：合并 className 并处理 Tailwind 冲突。
// 新版 shadcn 官方实现改为直接转发 cn 包（clsx + tailwind-merge 的替代品）。
export { cn } from 'cn'
