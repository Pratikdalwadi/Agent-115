import { spawn } from 'child_process';
import { promises as fs } from 'fs';
import { join } from 'path';
import { nanoid } from 'nanoid';

export interface AnnotationOptions {
  targets: string[];
  caseInsensitive?: boolean;
  borderWidth?: number;
  color?: [number, number, number];
}

export interface AnnotationResult {
  success: boolean;
  annotatedFilePath?: string;
  totalAnnotations?: number;
  error?: string;
}

export class PdfAnnotationService {
  private pythonServiceUrl = "http://127.0.0.1:8001";
  private tempDir = join(process.cwd(), 'uploads', 'temp');

  constructor() {
    this.ensureTempDir();
  }

  private async ensureTempDir() {
    try {
      await fs.mkdir(this.tempDir, { recursive: true });
    } catch (error) {
      console.warn('Could not create temp directory:', error);
    }
  }

  /**
   * Annotate a PDF by drawing boxes around target words using PyMuPDF
   */
  async annotatePdf(
    inputFilePath: string,
    options: AnnotationOptions
  ): Promise<AnnotationResult> {
    try {
      const outputFileName = `annotated_${nanoid()}.pdf`;
      const outputFilePath = join(this.tempDir, outputFileName);

      // Prepare arguments for Python script
      const targets = options.targets.length > 0 ? options.targets : ['YES'];
      const args = [
        join(process.cwd(), 'python_ocr', 'annotate_boxes.py'),
        inputFilePath,
        outputFilePath,
        ...targets
      ];

      console.log(`🎯 Starting PDF annotation with targets: ${targets.join(', ')}`);

      // Execute Python annotation script
      const result = await this.executePythonScript(args);
      
      if (result.success) {
        // Verify the output file was created
        try {
          await fs.access(outputFilePath);
          console.log(`✅ PDF annotation completed: ${outputFilePath}`);
          
          return {
            success: true,
            annotatedFilePath: outputFilePath,
            totalAnnotations: result.totalAnnotations || 0
          };
        } catch (error) {
          return {
            success: false,
            error: 'Annotated file was not created successfully'
          };
        }
      } else {
        return {
          success: false,
          error: result.error || 'Annotation process failed'
        };
      }

    } catch (error) {
      console.error('PDF annotation error:', error);
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Unknown annotation error'
      };
    }
  }

  /**
   * Execute Python annotation script using child process
   */
  private executePythonScript(args: string[]): Promise<{ success: boolean; totalAnnotations?: number; error?: string }> {
    return new Promise((resolve) => {
      const pythonProcess = spawn('python3', args, {
        cwd: process.cwd(),
        stdio: ['pipe', 'pipe', 'pipe']
      });

      let stdout = '';
      let stderr = '';

      pythonProcess.stdout.on('data', (data) => {
        stdout += data.toString();
      });

      pythonProcess.stderr.on('data', (data) => {
        stderr += data.toString();
      });

      pythonProcess.on('close', (code) => {
        if (code === 0) {
          // Parse any output for annotation count
          const annotationMatch = stdout.match(/(\d+)\s+annotations?/i);
          const totalAnnotations = annotationMatch ? parseInt(annotationMatch[1]) : 0;
          
          resolve({
            success: true,
            totalAnnotations
          });
        } else {
          console.error('Python script error:', stderr);
          resolve({
            success: false,
            error: stderr || 'Python script execution failed'
          });
        }
      });

      pythonProcess.on('error', (error) => {
        console.error('Python process error:', error);
        resolve({
          success: false,
          error: error.message
        });
      });
    });
  }

  /**
   * Clean up temporary annotation files
   */
  async cleanupTempFiles(filePath: string): Promise<void> {
    try {
      await fs.unlink(filePath);
      console.log(`🗑️ Cleaned up temp file: ${filePath}`);
    } catch (error) {
      console.warn('Could not clean up temp file:', error);
    }
  }

  /**
   * Get available annotation targets (could be extended with AI-powered target detection)
   */
  async suggestAnnotationTargets(documentId: string): Promise<string[]> {
    // For now, return common annotation targets
    // In the future, this could use AI to analyze the document and suggest relevant terms
    return [
      'YES', 'NO', 'APPROVED', 'DENIED', 'SIGNATURE', 'DATE',
      'AMOUNT', 'TOTAL', 'NAME', 'ADDRESS', 'EMAIL', 'PHONE'
    ];
  }
}

export const pdfAnnotationService = new PdfAnnotationService();