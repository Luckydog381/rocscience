import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Button } from '../components/ui/button';
// import { Button } from './ui/button';

interface UploadedFile {
    file_id: string;
    filename: string;
    upload_date: string;
    word_count: number;
    char_count: number;
    status: string;
    source: string;
}

interface FileUploadResponse {
    message: string;
    filename: string;
    file_id: string;
    word_count: number;
    char_count: number;
    status: string;
}

interface ListFilesResponse {
    files: UploadedFile[];
    total_files: number;
}

const FileUpload = () => {
    const [file, setFile] = useState<File | null>(null);
    const [uploading, setUploading] = useState<boolean>(false);
    const [message, setMessage] = useState<string>('');
    const [messageType, setMessageType] = useState<'success' | 'error' | 'info'>('info');
    const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
    const [loadingFiles, setLoadingFiles] = useState<boolean>(false);

    // Load uploaded files when component mounts
    useEffect(() => {
        loadUploadedFiles();
    }, []);

    const loadUploadedFiles = async () => {
        setLoadingFiles(true);
        try {
            const response = await axios.get<ListFilesResponse>('http://localhost:8000/api/rag/files');
            setUploadedFiles(response.data.files);
        } catch (error) {
            console.error('Error loading uploaded files:', error);
        } finally {
            setLoadingFiles(false);
        }
    };

    const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        if (event.target.files) {
            setFile(event.target.files[0]);
            setMessage('');
        }
    };

    const handleUpload = async () => {
        if (!file) {
            setMessage('Please select a file first.');
            setMessageType('error');
            return;
        }

        // Validate file type
        if (!file.name.endsWith('.txt')) {
            setMessage('Only .txt files are allowed.');
            setMessageType('error');
            return;
        }

        // Validate file size (10MB limit)
        const maxSize = 10 * 1024 * 1024; // 10MB
        if (file.size > maxSize) {
            setMessage('File size too large. Maximum allowed size is 10MB.');
            setMessageType('error');
            return;
        }

        const formData = new FormData();
        formData.append('file', file);

        setUploading(true);
        setMessage('');

        try {
            console.log('Uploading file:', file.name);
            const response = await axios.post<FileUploadResponse>(
                'http://localhost:8000/api/rag/upload', 
                formData, 
                {
                    headers: {
                        'Content-Type': 'multipart/form-data',
                    },
                }
            );
            
            console.log('Upload response:', response.data);
            setMessage(
                `File "${response.data.filename}" uploaded successfully! ` +
                `Word count: ${response.data.word_count}, Characters: ${response.data.char_count}`
            );
            setMessageType('success');
            
            // Clear the file input
            setFile(null);
            const fileInput = document.getElementById('file-input') as HTMLInputElement;
            if (fileInput) {
                fileInput.value = '';
            }

            // Reload the file list
            await loadUploadedFiles();
            
        } catch (error: unknown) {
            console.error('Upload error:', error);
            if (axios.isAxiosError(error)) {
                const errorMessage = error.response?.data?.detail || 'An error occurred during upload.';
                setMessage(errorMessage);
            } else {
                setMessage('An unexpected error occurred.');
            }
            setMessageType('error');
        } finally {
            setUploading(false);
        }
    };

    const handleDeleteFile = async (fileId: string, filename: string) => {
        if (!confirm(`Are you sure you want to delete "${filename}"?`)) {
            return;
        }

        try {
            await axios.delete(`http://localhost:8000/api/rag/files/${fileId}`);
            setMessage(`File "${filename}" deleted successfully.`);
            setMessageType('success');
            
            // Reload the file list
            await loadUploadedFiles();
        } catch (error) {
            console.error('Delete error:', error);
            if (axios.isAxiosError(error)) {
                const errorMessage = error.response?.data?.detail || 'An error occurred during deletion.';
                setMessage(errorMessage);
            } else {
                setMessage('An unexpected error occurred.');
            }
            setMessageType('error');
        }
    };

    const formatDate = (dateString: string) => {
        try {
            return new Date(dateString).toLocaleString();
        } catch {
            return dateString;
        }
    };

    const formatFileSize = (chars: number) => {
        if (chars < 1024) return `${chars} chars`;
        if (chars < 1024 * 1024) return `${(chars / 1024).toFixed(1)}KB`;
        return `${(chars / (1024 * 1024)).toFixed(1)}MB`;
    };

    return (
        <div className="w-full max-w-4xl mx-auto p-6 space-y-6">
            {/* Upload Section */}
            <div className="border rounded-lg p-6 bg-white">
                <h2 className="text-2xl font-bold mb-4">Upload Text File to Vector Database</h2>
                <p className="text-gray-600 mb-4">
                    Upload .txt files to add them to the knowledge base for AI queries. 
                    Files will be processed and indexed automatically.
                </p>

                {/* Format Example */}
                <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                    <h4 className="font-semibold text-blue-900 mb-2">Expected File Format:</h4>
                    <pre className="text-sm text-blue-800 bg-white p-3 rounded border whitespace-pre-wrap">
{`Link: https://example.com
Your document content here...
This is the main content that will be indexed.`}
                    </pre>
                    <p className="text-sm text-blue-700 mt-2">
                        • First line should contain "Link: " followed by the URL (optional)<br/>
                        • Rest of the file will be treated as document content
                    </p>
                </div>
                
                <div className="space-y-4">
                    <div>
                        <label htmlFor="file-input" className="block text-sm font-medium text-gray-700 mb-2">
                            Select .txt file (max 10MB)
                        </label>
                        <input 
                            id="file-input"
                            type="file" 
                            accept=".txt" 
                            onChange={handleFileChange}
                            className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                        />
                    </div>
                    
                    {file && (
                        <div className="text-sm text-gray-600">
                            Selected: {file.name} ({formatFileSize(file.size)})
                        </div>
                    )}
                    
                    <Button 
                        onClick={handleUpload} 
                        disabled={!file || uploading}
                        className="w-full sm:w-auto"
                    >
                        {uploading ? 'Uploading...' : 'Upload File'}
                    </Button>
                </div>

                {message && (
                    <div className={`mt-4 p-3 rounded-lg ${
                        messageType === 'success' ? 'bg-green-50 text-green-800 border border-green-200' :
                        messageType === 'error' ? 'bg-red-50 text-red-800 border border-red-200' :
                        'bg-blue-50 text-blue-800 border border-blue-200'
                    }`}>
                        {message}
                    </div>
                )}
            </div>

            {/* Uploaded Files Section */}
            <div className="border rounded-lg p-6 bg-white">
                <div className="flex justify-between items-center mb-4">
                    <h3 className="text-xl font-bold">Uploaded Files</h3>
                    <Button 
                        onClick={loadUploadedFiles} 
                        disabled={loadingFiles}
                        variant="outline"
                        size="sm"
                    >
                        {loadingFiles ? 'Loading...' : 'Refresh'}
                    </Button>
                </div>

                {loadingFiles ? (
                    <div className="text-center py-8 text-gray-500">
                        Loading files...
                    </div>
                ) : uploadedFiles.length === 0 ? (
                    <div className="text-center py-8 text-gray-500">
                        No files uploaded yet. Upload a .txt file to get started.
                    </div>
                ) : (
                    <div className="space-y-3">
                        {uploadedFiles.map((file) => (
                            <div key={file.file_id} className="flex items-center justify-between p-4 border rounded-lg bg-gray-50">
                                <div className="flex-1">
                                    <div className="font-medium text-gray-900">{file.filename}</div>
                                    <div className="text-sm text-gray-500">
                                        Uploaded: {formatDate(file.upload_date)} • 
                                        Words: {file.word_count.toLocaleString()} • 
                                        Size: {formatFileSize(file.char_count)} • 
                                        Status: {file.status}
                                    </div>
                                    {file.source && file.source.startsWith('Link:') && (
                                        <div className="text-xs text-blue-600 mt-1">
                                            {file.source}
                                        </div>
                                    )}
                                </div>
                                <Button 
                                    onClick={() => handleDeleteFile(file.file_id, file.filename)}
                                    variant="outline"
                                    size="sm"
                                    className="ml-4 text-red-600 hover:text-red-800 hover:bg-red-50"
                                >
                                    Delete
                                </Button>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
};

export default FileUpload;