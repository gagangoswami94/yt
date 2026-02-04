import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export function formatDate(date) {
  if (!date) return '';
  const d = new Date(date);
  return d.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export function formatTime(date) {
  if (!date) return '';
  const d = new Date(date);
  return d.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function getStatusColor(status) {
  const colors = {
    draft: 'bg-muted text-muted-foreground',
    script_ready: 'bg-blue-500/20 text-blue-400',
    editing_ready: 'bg-purple-500/20 text-purple-400',
    video_processing: 'bg-yellow-500/20 text-yellow-400',
    completed: 'bg-green-500/20 text-green-400',
    failed: 'bg-red-500/20 text-red-400',
    pending: 'bg-yellow-500/20 text-yellow-400',
    processing: 'bg-blue-500/20 text-blue-400',
  };
  return colors[status] || colors.draft;
}

export function getStatusLabel(status) {
  const labels = {
    draft: 'Draft',
    script_ready: 'Script Ready',
    editing_ready: 'Editing Ready',
    video_processing: 'Processing Video',
    completed: 'Completed',
    failed: 'Failed',
    pending: 'Pending',
    processing: 'Processing',
  };
  return labels[status] || status;
}

export function getCategoryIcon(category) {
  const icons = {
    education: 'GraduationCap',
    entertainment: 'Sparkles',
    review: 'Star',
    tutorial: 'BookOpen',
    vlog: 'Video',
    commentary: 'MessageCircle',
    news: 'Newspaper',
    product_demo: 'Package',
    storytelling: 'Book',
    comedy: 'Smile',
    motivation: 'Flame',
  };
  return icons[category] || 'FileVideo';
}

export function truncateText(text, maxLength = 100) {
  if (!text || text.length <= maxLength) return text;
  return text.substring(0, maxLength) + '...';
}

export function copyToClipboard(text) {
  navigator.clipboard.writeText(text);
}
