'use client';

import { useState, useRef } from 'react';
import { Upload, Link as LinkIcon, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { APIClient } from '@/lib/api';

interface SidebarProps {
  namespace: string;
}

export function Sidebar({ namespace }: SidebarProps) {
  const [isUploadingPDF, setIsUploadingPDF] = useState(false);
  const [isIngestingURL, setIsIngestingURL] = useState(false);
  const [url, setUrl] = useState('');
  const [uploadStatus, setUploadStatus] = useState<string>('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploadingPDF(true);
    setUploadStatus('Uploading PDF...');

    try {
      const response = await APIClient.uploadPDF(file, namespace);
      setUploadStatus(
        `✓ Uploaded: ${response.num_chunks} chunks created`
      );
      setTimeout(() => setUploadStatus(''), 3000);
    } catch (error) {
      setUploadStatus('✗ Upload failed');
      console.error('Upload error:', error);
      setTimeout(() => setUploadStatus(''), 3000);
    } finally {
      setIsUploadingPDF(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleURLIngest = async () => {
    if (!url.trim()) return;

    setIsIngestingURL(true);
    setUploadStatus('Ingesting URL...');

    try {
      const response = await APIClient.ingestURL({
        url,
        namespace,
        crawl_depth: 1,
      });
      setUploadStatus(
        `✓ Ingested: ${response.num_pages} pages, ${response.num_chunks} chunks`
      );
      setUrl('');
      setTimeout(() => setUploadStatus(''), 3000);
    } catch (error) {
      setUploadStatus('✗ Ingestion failed');
      console.error('Ingestion error:', error);
      setTimeout(() => setUploadStatus(''), 3000);
    } finally {
      setIsIngestingURL(false);
    }
  };

  return (
    <div className="w-80 border-r bg-muted/10 p-4 flex flex-col gap-4">
      <div>
        <h2 className="text-lg font-semibold mb-2">Upload Documents</h2>
        <p className="text-sm text-muted-foreground mb-4">
          Add PDFs or web pages to your knowledge base
        </p>
      </div>

      <div className="space-y-4">
        <div>
          <label className="text-sm font-medium mb-2 block">
            Upload PDF
          </label>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf"
            onChange={handleFileUpload}
            disabled={isUploadingPDF}
            className="hidden"
            id="pdf-upload"
          />
          <Button
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploadingPDF}
            className="w-full"
            variant="outline"
          >
            {isUploadingPDF ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Uploading...
              </>
            ) : (
              <>
                <Upload className="mr-2 h-4 w-4" />
                Choose PDF File
              </>
            )}
          </Button>
        </div>

        <div>
          <label className="text-sm font-medium mb-2 block">
            Ingest URL
          </label>
          <div className="flex gap-2">
            <Input
              type="url"
              placeholder="https://example.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              disabled={isIngestingURL}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  handleURLIngest();
                }
              }}
            />
            <Button
              onClick={handleURLIngest}
              disabled={isIngestingURL || !url.trim()}
              size="icon"
            >
              {isIngestingURL ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <LinkIcon className="h-4 w-4" />
              )}
            </Button>
          </div>
        </div>

        {uploadStatus && (
          <div className="text-sm p-3 rounded-md bg-muted">
            {uploadStatus}
          </div>
        )}
      </div>

      <div className="mt-auto pt-4 border-t">
        <div className="text-xs text-muted-foreground">
          <p className="mb-1">
            <strong>Namespace:</strong> {namespace}
          </p>
          <p>
            All uploaded documents are stored in this namespace
          </p>
        </div>
      </div>
    </div>
  );
}
