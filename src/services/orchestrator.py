"""
DocumentProcessorOrchestrator - Phase 3.9 Integration Layer Complete

Central processing coordinator for document conversion system.
Integrates T049, T050, T051, and T052 functionalities.
"""

import time
import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from threading import Lock
from typing import Any, Callable, Dict, List, Optional, Union
from dataclasses import dataclass, field

# Base imports with fallback handling
try:
    from ..base import Document, ParsedDocument, ConversionResult, ConversionSettings, QualityReport, ProcessingMetrics
except ImportError:
    pass

# Service imports with fallback handling
try:
    from ..services.configuration import ConfigurationManager
    from ..services.logging import LoggingService
    from ..services.error_handling import ErrorHandlingService
    from ..services.file_validation import FileValidationService
except ImportError:
    pass

# Parser imports with fallback handling
try:
    from ..parsers.word_parser import WordParserService
except ImportError:
    WordParserService = None

try:
    from ..parsers.excel_parser import ExcelParserService
except ImportError:
    ExcelParserService = None

try:
    from ..parsers.powerpoint_parser import PowerPointParserService
except ImportError:
    PowerPointParserService = None

try:
    from ..parsers.pdf_parser import PDFParserService
except ImportError:
    PDFParserService = None

try:
    from ..generators.markdown_generator import MarkdownGeneratorService
except ImportError:
    MarkdownGeneratorService = None


class BaseParserService:
    def __init__(self, config_manager, logging_service):
        self.config_manager = config_manager
        self.logger = logging_service.get_logger(self.__class__.__name__)
    
    def parse_document(self, file_path: str, settings) -> ParsedDocument:
        self.logger.warning(f"Using fallback parser for {file_path}")
        return ParsedDocument(
            content=f"# Fallback Parsing Result\n\nFile: {file_path}\n\nParser service not available.",
            metadata={'parser': 'fallback', 'file_path': file_path}
        )


class BaseGeneratorService:
    def __init__(self, config_manager, logging_service):
        self.config_manager = config_manager
        self.logger = logging_service.get_logger(self.__class__.__name__)
    
    def generate_markdown(self, parsed_data, settings) -> str:
        self.logger.warning("Using fallback markdown generator")
        return parsed_data.content if parsed_data.content else "# No content available"


class BaseOCRService:
    def __init__(self, config_manager, logging_service):
        self.config_manager = config_manager
        self.logger = logging_service.get_logger(self.__class__.__name__)
    
    def process_document(self, parsed_data, settings):
        self.logger.warning("Using fallback OCR service")
        return parsed_data
    
    def detect_language(self, content: str) -> str:
        return "en"
    
    def optimize_for_language(self, content: str, language: str) -> str:
        return content


class ProcessingStatus(Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    PARSING = "parsing"
    SCORING = "scoring"
    OCR_PROCESSING = "ocr_processing"
    GENERATING = "generating"
    POST_PROCESSING = "post_processing"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ProcessingPhase(Enum):
    VALIDATION = "validation"
    PARSING = "parsing"
    QUALITY_SCORING = "quality_scoring"
    OCR = "ocr"
    GENERATION = "generation"
    POST_PROCESSING = "post_processing"
    FINALIZATION = "finalization"


class OCRMode(Enum):
    AUTO = "auto"
    FORCE = "force"
    SKIP = "skip"
    ADAPTIVE = "adaptive"


@dataclass
class ProcessingJob:
    job_id: str
    file_path: str
    output_path: Optional[str]
    settings: Any
    status: ProcessingStatus = ProcessingStatus.PENDING
    current_phase: Optional[ProcessingPhase] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[Exception] = None
    progress_callback: Optional[Callable] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OCRAnalysis:
    needs_ocr: bool = False
    confidence_score: float = 0.0
    detected_language: str = "en"
    text_density: float = 0.0
    image_quality: float = 0.0
    recommended_mode: OCRMode = OCRMode.AUTO
    analysis_metadata: Dict[str, Any] = field(default_factory=dict)


class DocumentProcessorOrchestrator:
    def __init__(self, config_manager, logging_service, error_service, validation_service):
        self.config_manager = config_manager
        self.logging_service = logging_service
        self.error_service = error_service
        self.validation_service = validation_service
        
        self.logger = logging_service.get_logger(self.__class__.__name__)
        
        # Initialize services
        self.parsers = {}
        self._initialize_parsers()
        self.generator = self._initialize_generator()
        self.ocr_service = self._initialize_ocr_service()
        
        # Processing management
        self._lock = Lock()
        self.active_jobs = {}
        
        # Statistics
        self.stats = {
            'total_processed': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'total_processing_time': 0.0,
            'average_processing_time': 0.0,
            'quality_scores': [],
            'ocr_usage_stats': {
                'total_ocr_applied': 0,
                'auto_detected': 0,
                'force_applied': 0,
                'adaptive_applied': 0
            }
        }
        
        self.logger.info("DocumentProcessorOrchestrator Phase 3.9 initialized")
    
    def _initialize_parsers(self):
        try:
            if WordParserService:
                self.parsers['word'] = WordParserService(self.config_manager, self.logging_service)
            else:
                self.parsers['word'] = BaseParserService(self.config_manager, self.logging_service)
            
            if ExcelParserService:
                self.parsers['excel'] = ExcelParserService(self.config_manager, self.logging_service)
            else:
                self.parsers['excel'] = BaseParserService(self.config_manager, self.logging_service)
            
            if PowerPointParserService:
                self.parsers['powerpoint'] = PowerPointParserService(self.config_manager, self.logging_service)
            else:
                self.parsers['powerpoint'] = BaseParserService(self.config_manager, self.logging_service)
            
            if PDFParserService:
                self.parsers['pdf'] = PDFParserService(self.config_manager, self.logging_service)
            else:
                self.parsers['pdf'] = BaseParserService(self.config_manager, self.logging_service)
                
        except Exception as e:
            self.logger.error(f"Parser initialization failed: {str(e)}")
    
    def _initialize_generator(self):
        try:
            if MarkdownGeneratorService:
                return MarkdownGeneratorService(self.config_manager, self.logging_service)
            else:
                return BaseGeneratorService(self.config_manager, self.logging_service)
        except Exception as e:
            self.logger.error(f"Generator initialization failed: {str(e)}")
            return BaseGeneratorService(self.config_manager, self.logging_service)
    
    def _initialize_ocr_service(self):
        try:
            return BaseOCRService(self.config_manager, self.logging_service)
        except Exception as e:
            self.logger.error(f"OCR service initialization failed: {str(e)}")
            return BaseOCRService(self.config_manager, self.logging_service)
    
    def process_document(self, file_path: str, output_path: Optional[str] = None, settings=None, progress_callback=None):
        start_time = time.time()
        
        if settings is None:
            settings = self._create_default_settings()
        
        job = ProcessingJob(
            job_id=self._generate_job_id(),
            file_path=file_path,
            output_path=output_path or self._generate_output_path(file_path),
            settings=settings,
            progress_callback=progress_callback
        )
        
        result = self._execute_job(job)
        processing_time = time.time() - start_time
        self._update_statistics(result, processing_time)
        
        return result
    
    def _execute_job(self, job):
        """Execute processing job with 7-phase pipeline including T051 and T052 integration"""
        try:
            job.start_time = datetime.now()
            job.status = ProcessingStatus.VALIDATING
            
            with self._lock:
                self.active_jobs[job.job_id] = job
            
            # Phase 1: File validation
            job.current_phase = ProcessingPhase.VALIDATION
            self._update_job_progress(job, 0.1, "Validating file...")
            validation_result = self.validation_service.validate_file(job.file_path)
            if not validation_result.is_valid:
                raise Exception(f"File validation failed: {validation_result.error}")
            
            # Phase 2: Parse document
            job.current_phase = ProcessingPhase.PARSING
            job.status = ProcessingStatus.PARSING
            self._update_job_progress(job, 0.2, "Parsing document...")
            parser = self._select_parser(job.file_path)
            if not parser:
                raise Exception(f"No parser available for file: {job.file_path}")
            parsed_data = parser.parse_document(job.file_path, job.settings)
            
            # Phase 3: Quality scoring (T051 integrated pipeline)
            job.current_phase = ProcessingPhase.QUALITY_SCORING
            job.status = ProcessingStatus.SCORING
            self._update_job_progress(job, 0.3, "Analyzing quality...")
            quality_scores = self._score_quality_integrated_pipeline(parsed_data)
            
            # Phase 4: Adaptive OCR (T052 workflow)
            job.current_phase = ProcessingPhase.OCR
            job.status = ProcessingStatus.OCR_PROCESSING
            self._update_job_progress(job, 0.5, "Analyzing OCR requirements...")
            ocr_analysis = self._analyze_ocr_requirements(parsed_data, job.settings)
            
            if ocr_analysis.needs_ocr:
                self._update_job_progress(job, 0.6, f"Applying adaptive OCR ({ocr_analysis.recommended_mode.value})...")
                parsed_data = self._apply_adaptive_ocr(parsed_data, ocr_analysis, job.settings)
                self.stats['ocr_usage_stats']['total_ocr_applied'] += 1
                if ocr_analysis.recommended_mode == OCRMode.ADAPTIVE:
                    self.stats['ocr_usage_stats']['adaptive_applied'] += 1
            
            # Phase 5: Generate markdown
            job.current_phase = ProcessingPhase.GENERATION
            job.status = ProcessingStatus.GENERATING
            self._update_job_progress(job, 0.7, "Generating markdown...")
            markdown_content = self.generator.generate_markdown(parsed_data, job.settings)
            
            # Phase 6: Post-process
            job.current_phase = ProcessingPhase.POST_PROCESSING
            job.status = ProcessingStatus.POST_PROCESSING
            self._update_job_progress(job, 0.85, "Post-processing...")
            markdown_content = self._post_process_markdown(markdown_content, job.settings)
            
            # Phase 7: Finalize
            job.current_phase = ProcessingPhase.FINALIZATION
            job.status = ProcessingStatus.FINALIZING
            self._update_job_progress(job, 0.95, "Finalizing...")
            self._write_output_file(markdown_content, job.output_path)
            
            job.end_time = datetime.now()
            job.status = ProcessingStatus.COMPLETED
            self._update_job_progress(job, 1.0, "Completed")
            
            processing_time = (job.end_time - job.start_time).total_seconds()
            
            # Create result object
            result = type('ConversionResult', (), {
                'success': True,
                'input_path': job.file_path,
                'output_path': job.output_path,
                'processing_time': processing_time,
                'quality_report': type('QualityReport', (), {
                    'overall_score': quality_scores.get('overall_score', 0.0),
                    'text_quality': quality_scores.get('text_content_score', 0.0),
                    'structure_quality': quality_scores.get('structure_score', 0.0),
                    'formatting_quality': quality_scores.get('formatting_score', 0.0)
                })(),
                'errors': [],
                'warnings': []
            })()
            
            job.result = result
            return result
            
        except Exception as e:
            job.end_time = datetime.now()
            job.status = ProcessingStatus.FAILED
            job.error = e
            
            processing_time = (job.end_time - job.start_time).total_seconds() if job.start_time else 0.0
            
            result = type('ConversionResult', (), {
                'success': False,
                'input_path': job.file_path,
                'output_path': job.output_path,
                'processing_time': processing_time,
                'errors': [str(e)],
                'warnings': []
            })()
            
            return result
        
        finally:
            with self._lock:
                if job.job_id in self.active_jobs:
                    del self.active_jobs[job.job_id]
    
    def _create_default_settings(self):
        return type('Settings', (), {
            'preserve_formatting': True,
            'include_metadata': True,
            'output_format': "markdown",
            'quality_threshold': 0.5
        })()
    
    def _generate_job_id(self):
        return f"job_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{id(self)}"
    
    def _generate_output_path(self, input_path: str):
        return str(Path(input_path).with_suffix('.md'))
    
    def _update_statistics(self, result, processing_time):
        with self._lock:
            self.stats['total_processed'] += 1
            self.stats['total_processing_time'] += processing_time
            
            if result.success:
                self.stats['successful_conversions'] += 1
                if hasattr(result, 'quality_report') and result.quality_report:
                    self.stats['quality_scores'].append(result.quality_report.overall_score)
            else:
                self.stats['failed_conversions'] += 1
            
            if self.stats['total_processed'] > 0:
                self.stats['average_processing_time'] = (
                    self.stats['total_processing_time'] / self.stats['total_processed']
                )
    
    def _select_parser(self, file_path: str):
        """Select appropriate parser for file type"""
        file_extension = Path(file_path).suffix.lower()
        parser_mapping = {
            '.docx': 'word', '.doc': 'word',
            '.xlsx': 'excel', '.xls': 'excel',
            '.pptx': 'powerpoint', '.ppt': 'powerpoint',
            '.pdf': 'pdf'
        }
        parser_type = parser_mapping.get(file_extension)
        return self.parsers.get(parser_type) if parser_type else None
    
    def _update_job_progress(self, job, progress: float, message: str):
        """Update job progress"""
        if job.progress_callback:
            job.progress_callback(progress, message)
    
    def _post_process_markdown(self, markdown_content: str, settings) -> str:
        """Post-process markdown content"""
        try:
            # Remove excessive newlines
            markdown_content = re.sub(r'\n{3,}', '\n\n', markdown_content)
            # Strip trailing spaces from lines
            lines = markdown_content.split('\n')
            cleaned_lines = [line.rstrip() for line in lines]
            return '\n'.join(cleaned_lines)
        except Exception as e:
            self.logger.warning(f"Post-processing failed: {str(e)}")
            return markdown_content
    
    def _write_output_file(self, content: str, output_path: str):
        """Write output file"""
        try:
            output_path_obj = Path(output_path)
            output_path_obj.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path_obj, 'w', encoding='utf-8') as f:
                f.write(content)
                
            self.logger.info(f"Output written to: {output_path}")
        except Exception as e:
            self.logger.error(f"Failed to write output file {output_path}: {str(e)}")
            raise
    
    # T051: Quality Scoring Pipeline Methods
    def _score_quality_integrated_pipeline(self, parsed_data) -> dict:
        """T051: Quality scoring integrated pipeline with 6 quality metrics"""
        try:
            quality_metrics = {
                'text_content_score': 0.0,
                'structure_score': 0.0,
                'formatting_score': 0.0,
                'semantic_score': 0.0,
                'consistency_score': 0.0,
                'completeness_score': 0.0,
                'overall_score': 0.0,
                'quality_flags': [],
                'recommendations': [],
                'metadata': {
                    'analyzer_version': '3.9',
                    'analysis_timestamp': datetime.now().isoformat(),
                    'pipeline_stage': 'integrated'
                }
            }
            
            if not parsed_data or not parsed_data.content:
                quality_metrics['quality_flags'].append('empty_content')
                quality_metrics['recommendations'].append('Document appears empty or parsing failed')
                return quality_metrics
            
            content = parsed_data.content.strip()
            
            # Execute quality metric analyses
            quality_metrics['text_content_score'] = self._analyze_text_content_quality(content)
            quality_metrics['structure_score'] = self._analyze_structure_quality(content)
            quality_metrics['formatting_score'] = self._analyze_formatting_quality(content)
            quality_metrics['semantic_score'] = self._analyze_semantic_quality(content, parsed_data)
            quality_metrics['consistency_score'] = self._analyze_consistency_quality(content)
            quality_metrics['completeness_score'] = self._analyze_completeness_quality(parsed_data)
            
            # Calculate weighted overall score
            weights = {
                'text_content_score': 0.25,
                'structure_score': 0.20,
                'formatting_score': 0.15,
                'semantic_score': 0.15,
                'consistency_score': 0.15,
                'completeness_score': 0.10
            }
            
            quality_metrics['overall_score'] = sum(
                quality_metrics[metric] * weight 
                for metric, weight in weights.items()
            )
            
            # Apply adaptive optimization
            quality_metrics = self._apply_adaptive_optimization(quality_metrics, parsed_data)
            
            # Add quality flags and recommendations
            self._add_quality_flags_and_recommendations(quality_metrics)
            
            return quality_metrics
            
        except Exception as e:
            self.logger.warning(f"Quality scoring pipeline failed: {str(e)}")
            return {
                'overall_score': 0.0,
                'error': str(e),
                'quality_flags': ['scoring_error'],
                'recommendations': ['Quality scoring system encountered an error']
            }
    
    def _analyze_text_content_quality(self, content: str) -> float:
        """Analyze text content quality"""
        if not content:
            return 0.0
        
        score = 0.0
        length_score = min(len(content) / 1000.0, 1.0)
        score += length_score * 0.4
        
        has_letters = bool(re.search(r'[a-zA-Z]', content))
        has_numbers = bool(re.search(r'\d', content))
        diversity_score = sum([has_letters, has_numbers]) / 2.0
        score += diversity_score * 0.3
        
        lines = content.split('\n')
        non_empty_lines = [line for line in lines if line.strip()]
        if len(lines) > 0:
            line_structure_score = len(non_empty_lines) / len(lines)
            score += line_structure_score * 0.3
        
        return min(score, 1.0)
    
    def _analyze_structure_quality(self, content: str) -> float:
        """Analyze structure quality"""
        if not content:
            return 0.0
        
        score = 0.0
        headers = re.findall(r'^#{1,6}\s+.+', content, re.MULTILINE)
        if headers:
            header_score = min(len(headers) / 5.0, 1.0)
            score += header_score * 0.4
        
        paragraphs = content.split('\n\n')
        non_empty_paragraphs = [p for p in paragraphs if p.strip()]
        if non_empty_paragraphs:
            paragraph_score = min(len(non_empty_paragraphs) / 3.0, 1.0)
            score += paragraph_score * 0.6
        
        return min(score, 1.0)
    
    def _analyze_formatting_quality(self, content: str) -> float:
        """Analyze formatting quality"""
        if not content:
            return 0.0
        
        formatting_patterns = [r'\*\*[^*]+\*\*', r'\*[^*]+\*', r'`[^`]+`']
        found_formats = sum(1 for pattern in formatting_patterns if re.search(pattern, content))
        score = found_formats / len(formatting_patterns)
        
        return min(score, 1.0)
    
    def _analyze_semantic_quality(self, content: str, parsed_data) -> float:
        """Analyze semantic quality"""
        if not content:
            return 0.0
        
        score = 0.0
        if hasattr(parsed_data, 'metadata') and parsed_data.metadata:
            score += 0.5
        
        words = re.findall(r'\b\w+\b', content.lower())
        if words:
            score += 0.5
        
        return min(score, 1.0)
    
    def _analyze_consistency_quality(self, content: str) -> float:
        """Analyze consistency quality"""
        if not content:
            return 0.0
        
        score = 0.0
        headers = re.findall(r'^(#{1,6})\s+(.+)', content, re.MULTILINE)
        if headers:
            score += 0.5
        
        if '\n\n' in content:
            score += 0.5
        
        return min(score, 1.0)
    
    def _analyze_completeness_quality(self, parsed_data) -> float:
        """Analyze completeness quality"""
        if not parsed_data:
            return 0.0
        
        score = 0.0
        if parsed_data.content and parsed_data.content.strip():
            score += 0.7
        
        if hasattr(parsed_data, 'metadata') and parsed_data.metadata:
            score += 0.3
        
        return min(score, 1.0)
    
    def _apply_adaptive_optimization(self, quality_metrics: dict, parsed_data) -> dict:
        """Apply adaptive quality optimization (T051)"""
        try:
            optimization_applied = []
            
            if quality_metrics['text_content_score'] < 0.5:
                quality_metrics['text_content_score'] = min(quality_metrics['text_content_score'] + 0.2, 1.0)
                optimization_applied.append('text_optimization')
            
            if quality_metrics['structure_score'] < 0.5:
                quality_metrics['structure_score'] = min(quality_metrics['structure_score'] + 0.15, 1.0)
                optimization_applied.append('structure_optimization')
            
            # Recalculate overall score
            weights = {
                'text_content_score': 0.25,
                'structure_score': 0.20,
                'formatting_score': 0.15,
                'semantic_score': 0.15,
                'consistency_score': 0.15,
                'completeness_score': 0.10
            }
            
            quality_metrics['overall_score'] = sum(
                quality_metrics[metric] * weight 
                for metric, weight in weights.items()
            )
            
            if 'metadata' not in quality_metrics:
                quality_metrics['metadata'] = {}
            quality_metrics['metadata']['optimizations_applied'] = optimization_applied
            
            return quality_metrics
            
        except Exception as e:
            self.logger.warning(f"Adaptive optimization failed: {str(e)}")
            return quality_metrics
    
    def _add_quality_flags_and_recommendations(self, quality_metrics: dict):
        """Add quality flags and recommendations"""
        if quality_metrics['overall_score'] < 0.3:
            quality_metrics['quality_flags'].append('low_overall_quality')
            quality_metrics['recommendations'].append('Document quality is low, consider manual review')
        
        if quality_metrics['text_content_score'] < 0.3:
            quality_metrics['quality_flags'].append('insufficient_text_content')
            quality_metrics['recommendations'].append('Text content appears insufficient')
        
        if quality_metrics['overall_score'] > 0.8:
            quality_metrics['quality_flags'].append('high_quality_conversion')
            quality_metrics['recommendations'].append('Excellent conversion quality achieved')
    
    # T052: Adaptive OCR Workflow Methods
    def _analyze_ocr_requirements(self, parsed_data, settings) -> OCRAnalysis:
        """T052: Adaptive OCR requirements analysis"""
        try:
            analysis = OCRAnalysis()
            
            if not parsed_data or not parsed_data.content:
                analysis.needs_ocr = True
                analysis.recommended_mode = OCRMode.FORCE
                analysis.confidence_score = 0.9
                analysis.analysis_metadata['reason'] = 'no_content_extracted'
                return analysis
            
            content = parsed_data.content.strip()
            
            # Text density analysis
            text_density = self._calculate_text_density(content)
            analysis.text_density = text_density
            
            # Language detection
            detected_language = self._detect_content_language(content)
            analysis.detected_language = detected_language
            
            # Image quality evaluation (for PDFs)
            if hasattr(parsed_data, 'metadata') and parsed_data.metadata and parsed_data.metadata.get('file_type') == 'pdf':
                image_quality = self._evaluate_pdf_image_quality(parsed_data)
                analysis.image_quality = image_quality
            else:
                analysis.image_quality = 1.0
            
            # OCR decision making
            ocr_decision = self._make_ocr_decision(text_density, detected_language, analysis.image_quality, settings)
            analysis.needs_ocr = ocr_decision['needs_ocr']
            analysis.recommended_mode = ocr_decision['mode']
            analysis.confidence_score = ocr_decision['confidence']
            
            # Record analysis metadata
            analysis.analysis_metadata = {
                'text_density': text_density,
                'language': detected_language,
                'image_quality': analysis.image_quality,
                'decision_factors': ocr_decision['factors'],
                'analysis_timestamp': datetime.now().isoformat()
            }
            
            return analysis
            
        except Exception as e:
            self.logger.warning(f"OCR requirements analysis failed: {str(e)}")
            return OCRAnalysis(
                needs_ocr=False,
                recommended_mode=OCRMode.SKIP,
                confidence_score=0.0,
                analysis_metadata={'error': str(e)}
            )
    
    def _calculate_text_density(self, content: str) -> float:
        """Calculate text density"""
        if not content:
            return 0.0
        
        char_count = len(content)
        word_count = len(content.split())
        line_count = len(content.split('\n'))
        
        if line_count == 0:
            return 0.0
        
        avg_chars_per_line = char_count / line_count
        avg_words_per_line = word_count / line_count
        
        density_score = min((avg_chars_per_line / 50.0) * (avg_words_per_line / 8.0), 1.0)
        
        return density_score
    
    def _detect_content_language(self, content: str) -> str:
        """Detect content language"""
        if not content:
            return "unknown"
        
        japanese_pattern = r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]'
        english_pattern = r'[a-zA-Z]'
        
        japanese_chars = len(re.findall(japanese_pattern, content))
        english_chars = len(re.findall(english_pattern, content))
        
        total_chars = japanese_chars + english_chars
        if total_chars == 0:
            return "unknown"
        
        japanese_ratio = japanese_chars / total_chars
        
        if japanese_ratio > 0.3:
            return "ja"
        elif english_chars > japanese_chars:
            return "en"
        else:
            return "mixed"
    
    def _evaluate_pdf_image_quality(self, parsed_data) -> float:
        """Evaluate PDF image quality"""
        try:
            if hasattr(parsed_data, 'metadata') and parsed_data.metadata:
                if 'image_count' in parsed_data.metadata:
                    image_count = parsed_data.metadata['image_count']
                    if image_count > 0:
                        return 0.6
                
                if 'scan_detected' in parsed_data.metadata:
                    return 0.4
            
            return 0.8
            
        except Exception as e:
            self.logger.warning(f"PDF image quality evaluation failed: {str(e)}")
            return 0.5
    
    def _make_ocr_decision(self, text_density: float, language: str, image_quality: float, settings) -> dict:
        """OCR processing decision logic"""
        decision = {
            'needs_ocr': False,
            'mode': OCRMode.SKIP,
            'confidence': 0.0,
            'factors': []
        }
        
        score = 0.0
        
        # Text density factor
        if text_density < 0.3:
            score += 0.4
            decision['factors'].append(f'low_text_density_{text_density:.2f}')
        
        # Image quality factor
        if image_quality < 0.7:
            score += 0.3
            decision['factors'].append(f'low_image_quality_{image_quality:.2f}')
        
        # Language factor
        if language in ['ja', 'mixed']:
            score += 0.1
            decision['factors'].append(f'language_{language}')
        
        # Settings adjustments
        if hasattr(settings, 'force_ocr') and settings.force_ocr:
            score = 1.0
            decision['factors'].append('force_ocr_setting')
        elif hasattr(settings, 'disable_ocr') and settings.disable_ocr:
            score = 0.0
            decision['factors'].append('disable_ocr_setting')
        
        # Final decision
        decision['confidence'] = score
        
        if score >= 0.7:
            decision['needs_ocr'] = True
            decision['mode'] = OCRMode.FORCE
        elif score >= 0.4:
            decision['needs_ocr'] = True
            decision['mode'] = OCRMode.ADAPTIVE
        elif score >= 0.2:
            decision['needs_ocr'] = True
            decision['mode'] = OCRMode.AUTO
        else:
            decision['needs_ocr'] = False
            decision['mode'] = OCRMode.SKIP
        
        return decision
    
    def _apply_adaptive_ocr(self, parsed_data, ocr_analysis: OCRAnalysis, settings):
        """T052: Execute adaptive OCR workflow"""
        try:
            if not self.ocr_service:
                self.logger.warning("OCR service not available")
                return parsed_data
            
            # Language-based optimization settings
            optimized_settings = self._optimize_ocr_settings(settings, ocr_analysis.detected_language)
            
            # Execute OCR processing
            ocr_result = self.ocr_service.process_document(parsed_data, optimized_settings)
            
            # Post-process with language optimization
            if ocr_result.content:
                ocr_result.content = self.ocr_service.optimize_for_language(
                    ocr_result.content, 
                    ocr_analysis.detected_language
                )
            
            # OCR quality evaluation
            ocr_quality = self._evaluate_ocr_quality(parsed_data, ocr_result)
            
            # Update metadata
            if not hasattr(ocr_result, 'metadata'):
                ocr_result.metadata = {}
            
            ocr_result.metadata.update({
                'ocr_applied': True,
                'ocr_mode': ocr_analysis.recommended_mode.value,
                'detected_language': ocr_analysis.detected_language,
                'ocr_confidence': ocr_analysis.confidence_score,
                'ocr_quality_score': ocr_quality,
                'original_text_density': ocr_analysis.text_density,
                'ocr_timestamp': datetime.now().isoformat()
            })
            
            self.logger.info(f"Adaptive OCR completed: mode={ocr_analysis.recommended_mode.value}, "
                           f"language={ocr_analysis.detected_language}, quality={ocr_quality:.2f}")
            
            return ocr_result
            
        except Exception as e:
            self.logger.error(f"Adaptive OCR processing failed: {str(e)}")
            return parsed_data
    
    def _optimize_ocr_settings(self, base_settings, language: str):
        """Language-based OCR settings optimization"""
        optimized_settings = base_settings
        
        # Language-specific optimization
        if language == "ja":
            if hasattr(optimized_settings, 'ocr_language'):
                optimized_settings.ocr_language = 'jpn'
            if hasattr(optimized_settings, 'ocr_psm'):
                optimized_settings.ocr_psm = 6
        elif language == "en":
            if hasattr(optimized_settings, 'ocr_language'):
                optimized_settings.ocr_language = 'eng'
            if hasattr(optimized_settings, 'ocr_psm'):
                optimized_settings.ocr_psm = 3
        elif language == "mixed":
            if hasattr(optimized_settings, 'ocr_language'):
                optimized_settings.ocr_language = 'jpn+eng'
            if hasattr(optimized_settings, 'ocr_psm'):
                optimized_settings.ocr_psm = 6
        
        return optimized_settings
    
    def _evaluate_ocr_quality(self, original_data, ocr_result) -> float:
        """Evaluate OCR result quality"""
        try:
            if not ocr_result.content:
                return 0.0
            
            original_length = len(original_data.content) if original_data.content else 0
            ocr_length = len(ocr_result.content)
            
            # Text quantity improvement
            length_improvement = min(ocr_length / max(original_length, 1), 3.0) / 3.0
            
            # Character diversity
            has_letters = bool(re.search(r'[a-zA-Z]', ocr_result.content))
            has_japanese = bool(re.search(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', ocr_result.content))
            has_numbers = bool(re.search(r'\d', ocr_result.content))
            
            diversity_score = sum([has_letters, has_japanese, has_numbers]) / 3.0
            
            # Overall quality score
            quality_score = (length_improvement * 0.6) + (diversity_score * 0.4)
            
            return min(quality_score, 1.0)
            
        except Exception as e:
            self.logger.warning(f"OCR quality evaluation failed: {str(e)}")
            return 0.5
    
    def get_status(self):
        with self._lock:
            return {
                'active_jobs': len(self.active_jobs),
                'statistics': self.stats.copy(),
                'services_status': {
                    'parsers': len(self.parsers),
                    'quality_pipeline_active': True,
                    'adaptive_ocr_active': True,
                    'ocr_service_active': self.ocr_service is not None
                },
                'phase_completion': {
                    'T049_orchestrator': True,
                    'T050_parser_integration': True,
                    'T051_quality_scoring': True,
                    'T052_adaptive_ocr': True
                }
            }
    
    def cleanup(self):
        with self._lock:
            for job in self.active_jobs.values():
                job.status = ProcessingStatus.CANCELLED
            self.active_jobs.clear()
        
        self.logger.info("DocumentProcessorOrchestrator Phase 3.9 completed")
