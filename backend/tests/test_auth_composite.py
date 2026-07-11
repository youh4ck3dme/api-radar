"""
Test suite for composite authentication system.
Tests the actual CompositeAuthService and AuthMigrationService APIs.
"""

import pytest
from unittest.mock import Mock, patch
from fastapi import HTTPException

from app.auth_composite import CompositeAuthService, AuthMigrationService
from app.models import User


class TestCompositeAuthService:
    @pytest.fixture
    def composite_auth(self):
        return CompositeAuthService()

    @pytest.fixture
    def mock_db(self):
        return Mock()

    def test_initialization(self, composite_auth):
        assert composite_auth is not None
        assert hasattr(composite_auth, "authenticate_composite")
        assert hasattr(composite_auth, "login_composite")

    @patch("app.auth_composite.is_neon_trial_active", return_value=False)
    @patch("app.auth_composite.decode_access_token")
    @patch("app.auth_composite.CRUDUser.get_by_email")
    def test_authenticate_composite_local_success(
        self, mock_get_user, mock_decode, _mock_neon, composite_auth, mock_db
    ):
        mock_decode.return_value = {"sub": "test@example.com"}
        mock_user = Mock(spec=User)
        mock_user.email = "test@example.com"
        mock_user.is_active = True
        mock_get_user.return_value = mock_user

        credentials = Mock()
        credentials.credentials = "valid_token"

        result = composite_auth.authenticate_composite(credentials, mock_db)
        assert result.email == "test@example.com"

    @patch("app.auth_composite.is_neon_trial_active", return_value=False)
    @patch("app.auth_composite.decode_access_token")
    @patch("app.auth_composite.CRUDUser.get_by_email")
    def test_authenticate_composite_inactive_user(
        self, mock_get_user, mock_decode, _mock_neon, composite_auth, mock_db
    ):
        mock_decode.return_value = {"sub": "test@example.com"}
        mock_get_user.return_value = None

        credentials = Mock()
        credentials.credentials = "valid_token"

        with pytest.raises(HTTPException) as exc_info:
            composite_auth.authenticate_composite(credentials, mock_db)
        assert exc_info.value.status_code == 401

    @patch("app.auth_composite.is_neon_trial_active", return_value=False)
    @patch("app.auth_composite.decode_access_token")
    def test_authenticate_composite_invalid_payload(
        self, mock_decode, _mock_neon, composite_auth, mock_db
    ):
        mock_decode.return_value = {}

        credentials = Mock()
        credentials.credentials = "valid_token"

        with pytest.raises(HTTPException) as exc_info:
            composite_auth.authenticate_composite(credentials, mock_db)
        assert exc_info.value.status_code == 401

    @patch("app.auth_composite.is_neon_trial_active", return_value=True)
    @patch("app.auth_composite.get_neon_auth_user")
    @patch("app.auth_composite.decode_access_token")
    @patch("app.auth_composite.CRUDUser.get_by_email")
    def test_authenticate_composite_neon_success(
        self, mock_get_user, mock_decode, mock_neon_user, _mock_neon, composite_auth, mock_db
    ):
        mock_user = Mock(spec=User)
        mock_user.email = "neon@example.com"
        mock_neon_user.return_value = mock_user

        credentials = Mock()
        credentials.credentials = "neon_token"

        result = composite_auth.authenticate_composite(credentials, mock_db)
        assert result.email == "neon@example.com"
        mock_neon_user.assert_called_once()
        mock_decode.assert_not_called()

    @patch("app.auth_composite.is_neon_trial_active", return_value=True)
    @patch("app.auth_composite.get_neon_auth_user")
    @patch("app.auth_composite.decode_access_token")
    @patch("app.auth_composite.CRUDUser.get_by_email")
    def test_authenticate_composite_neon_fallback_to_local(
        self, mock_get_user, mock_decode, mock_neon_user, _mock_neon, composite_auth, mock_db
    ):
        mock_neon_user.side_effect = HTTPException(status_code=503, detail="Neon unavailable")
        mock_decode.return_value = {"sub": "test@example.com"}
        mock_user = Mock(spec=User)
        mock_user.email = "test@example.com"
        mock_user.is_active = True
        mock_get_user.return_value = mock_user

        credentials = Mock()
        credentials.credentials = "local_token"

        result = composite_auth.authenticate_composite(credentials, mock_db)
        assert result.email == "test@example.com"

    @patch("app.auth_composite.AuthService.authenticate_user")
    def test_login_composite_local_success(self, mock_auth, composite_auth, mock_db):
        mock_auth.return_value = {
            "access_token": "token",
            "refresh_token": "refresh",
            "token_type": "bearer",
            "user_id": 1,
            "email": "test@example.com",
        }

        result = composite_auth.login_composite("test@example.com", "password123", mock_db)
        assert result["access_token"] == "token"
        mock_auth.assert_called_once_with("test@example.com", "password123", mock_db)

    @patch("app.auth_composite.is_neon_trial_active", return_value=True)
    @patch("app.auth_composite.AuthService.authenticate_user")
    def test_login_composite_neon_redirect_on_failure(
        self, mock_auth, _mock_neon, composite_auth, mock_db
    ):
        mock_auth.side_effect = HTTPException(status_code=401, detail="Invalid credentials")

        with pytest.raises(HTTPException) as exc_info:
            composite_auth.login_composite("test@example.com", "wrong", mock_db)
        assert exc_info.value.status_code == 400
        assert "Neon Auth" in exc_info.value.detail

    @patch("app.auth_composite.is_neon_trial_active", return_value=False)
    @patch("app.auth_composite.AuthService.authenticate_user")
    def test_login_composite_re_raises_non_401(
        self, mock_auth, _mock_neon, composite_auth, mock_db
    ):
        mock_auth.side_effect = HTTPException(status_code=400, detail="Inactive user")

        with pytest.raises(HTTPException) as exc_info:
            composite_auth.login_composite("test@example.com", "pass", mock_db)
        assert exc_info.value.status_code == 400


class TestAuthMigrationService:
    @pytest.fixture
    def mock_db(self):
        db = Mock()
        db.add = Mock()
        db.commit = Mock()
        db.refresh = Mock()
        return db

    @patch("app.auth_composite.verify_neon_auth_token")
    @patch("app.auth_composite.CRUDUser.get_by_email")
    @patch("app.auth_composite.CRUDUser.create")
    def test_migrate_neon_to_local_new_user(
        self, mock_create, mock_get, mock_verify, mock_db
    ):
        mock_verify.return_value = {"email": "new@example.com"}
        mock_get.return_value = None
        mock_user = Mock(spec=User)
        mock_user.email = "new@example.com"
        mock_create.return_value = mock_user

        result = AuthMigrationService.migrate_neon_to_local("neon_token", "newpass", mock_db)
        assert result.email == "new@example.com"
        mock_create.assert_called_once()

    @patch("app.auth_composite.verify_neon_auth_token")
    @patch("app.auth_composite.CRUDUser.get_by_email")
    def test_migrate_neon_to_local_existing_user(self, mock_get, mock_verify, mock_db):
        mock_verify.return_value = {"email": "existing@example.com"}
        mock_user = Mock(spec=User)
        mock_user.email = "existing@example.com"
        mock_get.return_value = mock_user

        result = AuthMigrationService.migrate_neon_to_local("neon_token", "newpass", mock_db)
        assert result.email == "existing@example.com"
        mock_db.commit.assert_called_once()

    @patch("app.auth_composite.is_neon_trial_active", return_value=True)
    def test_check_auth_status(self, _mock_neon):
        status = AuthMigrationService.check_auth_status()
        assert status["local_auth_available"] is True
        assert status["neon_auth_active"] is True
        assert status["recommended_auth"] == "neon"
        assert "last_checked" in status
