import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, File, X, Loader2, FileText, ChevronDown, ChevronUp } from 'lucide-react';
import { uploadDocument } from '../services/api';

const FileUpload = ({ onUploadSuccess }) => {
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [error, setError] = useState(null);
  const [uploadedDocument, setUploadedDocument] = useState(null);
  const [showParsedContent, setShowParsedContent] = useState(false);

  const onDrop = useCallback(async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
      setError('Please upload a PDF file');
      return;
    }

    setIsUploading(true);
    setError(null);
    setUploadProgress('Uploading...');

    try {
      const result = await uploadDocument(file);
      setUploadProgress(`Processing complete! Added ${result.chunks_added} chunks`);
      setUploadedDocument(result);
      onUploadSuccess(result);
      setTimeout(() => {
        setIsUploading(false);
      }, 2000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed');
      setIsUploading(false);
      setUploadProgress(null);
      setUploadedDocument(null);
    }
  }, [onUploadSuccess]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    multiple: false,
    disabled: isUploading,
  });

  return (
    <div className="w-full">
      <div
        {...getRootProps()}
        className={`
          border-2 border-dashed rounded-lg p-8 text-center cursor-pointer
          transition-colors duration-200
          ${isDragActive ? 'border-primary-500 bg-primary-50' : 'border-gray-300 hover:border-gray-400'}
          ${isUploading ? 'opacity-50 cursor-not-allowed' : ''}
        `}
      >
        <input {...getInputProps()} />
        
        <div className="flex flex-col items-center gap-3">
          {isUploading ? (
            <Loader2 className="w-10 h-10 text-primary-500 animate-spin" />
          ) : (
            <Upload className={`w-10 h-10 ${isDragActive ? 'text-primary-500' : 'text-gray-400'}`} />
          )}
          
          <div className="text-gray-600">
            {isUploading ? (
              <span>{uploadProgress}</span>
            ) : isDragActive ? (
              <span>Drop the PDF here...</span>
            ) : (
              <>
                <span className="font-medium text-primary-600">Click to upload</span>
                <span> or drag and drop</span>
              </>
            )}
          </div>
          
          <p className="text-sm text-gray-500">
            PDF files up to 50MB
          </p>
        </div>
      </div>

      {error && (
        <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded-lg text-red-600 text-sm">
          <div className="flex items-center gap-2">
            <X className="w-4 h-4" />
            {error}
          </div>
        </div>
      )}

      {uploadProgress && !error && (
        <div className="mt-3 p-3 bg-green-50 border border-green-200 rounded-lg text-green-600 text-sm">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4" />
            {uploadProgress}
          </div>
        </div>
      )}

      {uploadedDocument && uploadedDocument.parsed_content && (
        <div className="mt-4 border rounded-lg overflow-hidden">
          <button
            onClick={() => setShowParsedContent(!showParsedContent)}
            className="w-full px-4 py-3 bg-gray-50 hover:bg-gray-100 flex items-center justify-between text-left transition-colors"
          >
            <div className="flex items-center gap-2">
              <FileText className="w-5 h-5 text-primary-600" />
              <div>
                <p className="font-medium text-gray-900">View Parsed Document Content</p>
                <p className="text-sm text-gray-500">
                  {uploadedDocument.total_chunks} chunks extracted from {uploadedDocument.filename}
                </p>
              </div>
            </div>
            {showParsedContent ? (
              <ChevronUp className="w-5 h-5 text-gray-400" />
            ) : (
              <ChevronDown className="w-5 h-5 text-gray-400" />
            )}
          </button>
          
          {showParsedContent && (
            <div className="p-4 bg-white border-t max-h-96 overflow-y-auto">
              <pre className="text-sm text-gray-700 whitespace-pre-wrap font-mono">
                {uploadedDocument.parsed_content}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default FileUpload;