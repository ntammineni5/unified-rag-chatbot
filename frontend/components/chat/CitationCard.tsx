'use client';

import { Citation } from '@/lib/types';
import { FileText, ExternalLink } from 'lucide-react';

interface CitationCardProps {
  citation: Citation;
  index: number;
}

export function CitationCard({ citation, index }: CitationCardProps) {
  return (
    <div className="p-3 rounded-lg border bg-card text-card-foreground hover:bg-accent transition-colors">
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="flex items-center gap-2">
          {citation.source_type === 'pdf' ? (
            <FileText className="h-4 w-4 text-muted-foreground" />
          ) : (
            <ExternalLink className="h-4 w-4 text-muted-foreground" />
          )}
          <span className="text-sm font-medium">
            [{index + 1}] {citation.title || 'Untitled'}
          </span>
        </div>
        {citation.score && (
          <span className="text-xs text-muted-foreground">
            {(citation.score * 100).toFixed(0)}%
          </span>
        )}
      </div>

      <p className="text-sm text-muted-foreground line-clamp-3 mb-2">
        {citation.text}
      </p>

      <div className="flex items-center gap-4 text-xs text-muted-foreground">
        {citation.page_number && (
          <span>Page {citation.page_number}</span>
        )}
        {citation.url && (
          <a
            href={citation.url}
            target="_blank"
            rel="noopener noreferrer"
            className="hover:underline flex items-center gap-1"
          >
            View source
            <ExternalLink className="h-3 w-3" />
          </a>
        )}
      </div>
    </div>
  );
}
