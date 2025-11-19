import React, { useState } from 'react';
import axios from 'axios';

function DocumentUpload({ apiUrl, onUploadSuccess, documentUploaded }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
      setUploadStatus(null);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setUploadStatus({ type: 'error', message: 'Please select a file first' });
      return;
    }

    setUploading(true);
    setUploadStatus(null);

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const response = await axios.post(`${apiUrl}/documents/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      console.log('Upload response:', response.data);

      setUploadStatus({
        type: 'success',
        message: `Document uploaded successfully! Created ${response.data.chunks_created} chunks.`,
      });

      onUploadSuccess(response.data.document_id);
    } catch (error) {
      console.error('Upload error:', error);
      setUploadStatus({
        type: 'error',
        message: error.response?.data?.detail || 'Failed to upload document',
      });
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="document-upload">
      <h2>Upload Document</h2>

      {!documentUploaded ? (
        <>
          <div className="upload-area" onClick={() => document.getElementById('file-input').click()}>
            <input
              id="file-input"
              type="file"
              accept=".pdf,.txt,.docx,.md"
              onChange={handleFileSelect}
            />
            <p>
              {selectedFile
                ? `Selected: ${selectedFile.name}`
                : 'Click to select a document (PDF, TXT, DOCX, MD)'}
            </p>
          </div>

          <button
            className="upload-button"
            onClick={handleUpload}
            disabled={!selectedFile || uploading}
            style={{ marginTop: '1rem' }}
          >
            {uploading ? 'Uploading...' : 'Upload Document'}
          </button>

          {uploadStatus && (
            <div className={`upload-status ${uploadStatus.type}`}>
              {uploadStatus.message}
            </div>
          )}
        </>
      ) : (
        <div className="upload-status success">
          Document uploaded and ready for queries!
        </div>
      )}
    </div>
  );
}

export default DocumentUpload;
