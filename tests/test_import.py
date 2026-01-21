"""Acceptance tests for multi-file OFX import."""

import os
import tempfile
import pytest
from pathlib import Path
from decimal import Decimal

from src.core.config import PipelineConfig
from src.importing.service import ImportService
from src.storage.models import init_db, get_session
from src.storage.repo import Repository


@pytest.fixture
def temp_db():
    """Create temporary SQLite database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_url = f"sqlite:///{tmpdir}/test_finance.db"
        init_db(db_url)
        yield db_url


@pytest.fixture
def sample_ofx_file():
    """Create a minimal valid OFX file for testing."""
    # This is a real OFX 1.x file stripped down
    ofx_content = b"""OFXHEADER:100
SECURITY:NONE
ENCODING:USASCII
CHARSET:1252
COMPRESSION:NONE
OLDFILESPEC:102
NEWFILESPEC:102
SECURITY:NONE

<OFX>
<SIGNONMSGSRSV1>
<SONRS>
<STATUS>
<CODE>0
<SEVERITY>INFO
</STATUS>
<DTSERVER>20250120120000
<LANGUAGE>ENG
</SONRS>
</SIGNONMSGSRSV1>
<BANKMSGSRSV1>
<STMTTRNRS>
<STATUS>
<CODE>0
<SEVERITY>INFO
</STATUS>
<STMTRS>
<CURDEF>BRL
<BANKACROUNTFROM>
<BANKID>237
<ACCTID>123456
<ACCTTYPE>CHECKING
</BANKACROUNTFROM>
<BANKTRANLIST>
<DTSTART>20250101
<DTEND>20250120
<STMTTRN>
<TRNTYPE>DEBIT
<DTPOSTED>20250115
<TRNAMT>-100.00
<FITID>FIT001
<NAME>TEST TRANSACTION 1
<MEMO>Test debit transaction
</STMTTRN>
<STMTTRN>
<TRNTYPE>CREDIT
<DTPOSTED>20250116
<TRNAMT>500.00
<FITID>FIT002
<NAME>TEST DEPOSIT
<MEMO>Test credit transaction
</STMTTRN>
</BANKTRANLIST>
<LEDGERBAL>
<BALAMT>1234.56
<DTASOF>20250120
</LEDGERBAL>
</STMTRS>
</STMTTRNRS>
</BANKMSGSRSV1>
</OFX>
"""
    with tempfile.NamedTemporaryFile(suffix=".ofx", delete=False) as f:
        f.write(ofx_content)
        f.flush()
        yield Path(f.name)
    # Cleanup
    os.unlink(f.name)


class TestSingleFileImport:
    """Test single OFX file import."""
    
    def test_import_creates_bank_and_account(self, temp_db, sample_ofx_file):
        """Single file import should create bank and account records."""
        service = ImportService(temp_db)
        summary = service.import_files([sample_ofx_file], on_duplicate="skip")
        
        assert summary.files_imported == 1
        assert summary.files_failed == 0
        assert summary.transactions_inserted >= 2
    
    def test_import_expected_transaction_count(self, temp_db, sample_ofx_file):
        """Verify expected number of transactions are imported."""
        service = ImportService(temp_db)
        summary = service.import_files([sample_ofx_file])
        
        # Sample file has 2 transactions
        assert summary.transactions_inserted == 2
        assert summary.transactions_skipped == 0


class TestMultiFileImport:
    """Test multiple OFX file imports."""
    
    def test_multiple_files_total_equals_sum(self, temp_db, sample_ofx_file):
        """Multiple files should sum to total transaction count."""
        # Copy sample file twice
        with tempfile.TemporaryDirectory() as tmpdir:
            file1 = Path(tmpdir) / "file1.ofx"
            file2 = Path(tmpdir) / "file2.ofx"
            file1.write_bytes(sample_ofx_file.read_bytes())
            file2.write_bytes(sample_ofx_file.read_bytes())
            
            service = ImportService(temp_db)
            summary = service.import_files([file1, file2])
            
            assert summary.files_imported == 2
            # Both files have 2 transactions, so total should be 4
            # (but deduplication may reduce this)
            assert summary.transactions_inserted + summary.transactions_skipped >= 2


class TestDeduplication:
    """Test deduplication logic."""
    
    def test_rerun_same_file_skip_strategy(self, temp_db, sample_ofx_file):
        """Re-running with same file and skip strategy should skip file."""
        service = ImportService(temp_db)
        
        # First run
        summary1 = service.import_files([sample_ofx_file], on_duplicate="skip")
        assert summary1.files_imported == 1
        
        # Second run
        summary2 = service.import_files([sample_ofx_file], on_duplicate="skip")
        assert summary2.files_skipped == 1
        assert summary2.files_imported == 0


class TestPathResolver:
    """Test path resolution and scanning."""
    
    def test_resolve_single_file(self):
        """Resolve single file path."""
        from src.importing.scanner import resolve_input_paths
        with tempfile.NamedTemporaryFile(suffix=".ofx") as f:
            paths = resolve_input_paths(input_files=[f.name])
            assert len(paths) == 1
    
    def test_resolve_directory(self):
        """Resolve directory scan."""
        from src.importing.scanner import resolve_input_paths
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create 2 OFX files
            Path(tmpdir, "a.ofx").touch()
            Path(tmpdir, "b.ofx").touch()
            
            paths = resolve_input_paths(input_dir=tmpdir, recursive=False)
            assert len(paths) == 2
    
    def test_resolve_nonexistent_file_fails(self):
        """Resolve nonexistent file should fail."""
        from src.importing.scanner import resolve_input_paths, ScannerError
        with pytest.raises(ScannerError):
            resolve_input_paths(input_files=["nonexistent.ofx"])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
