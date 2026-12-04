import circadian_scp_upload
import pytest
from packages.core import types


@pytest.mark.order(2)
@pytest.mark.integration
def test_uploading() -> None:
    """Check that the configured upload credentials can open a remote connection."""
    config = types.Config.load()
    if config.upload is None:
        return

    with circadian_scp_upload.client.RemoteConnection(
        config.upload.host.root,
        config.upload.user,
        config.upload.password,
    ) as remote_connection:
        transport = remote_connection.connection.transport
        if (transport is not None) and transport.is_active():
            return

    raise Exception("`circadian_scp_upload` should have raised an error")
