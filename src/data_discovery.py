"""
Data Discovery Module
====================

Automatically discover and catalog experimental data from the hierarchical
directory structure: data/{animal}/{date}/{task}/{data_type}/

This module scans the data directory and builds a comprehensive catalog
of all available sessions, handling metadata and validation.
"""

import os
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
import logging

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
import config

# Set up logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL), format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)


@dataclass
class DataSession:
    """Represents a single experimental session."""

    animal_id: str
    date: str
    task: str
    neural_data_path: Optional[Path] = None
    position_data_path: Optional[Path] = None
    animal_metadata: Dict = field(default_factory=dict)
    session_metadata: Dict = field(default_factory=dict)
    task_metadata: Dict = field(default_factory=dict)

    def __repr__(self):
        return f"DataSession({self.animal_id}, {self.date}, {self.task})"

    def has_neural_data(self) -> bool:
        """Check if neural data exists."""
        return self.neural_data_path is not None and self.neural_data_path.exists()

    def has_position_data(self) -> bool:
        """Check if position data exists."""
        return self.position_data_path is not None and self.position_data_path.exists()

    def is_complete(self) -> bool:
        """Check if session has both neural and position data."""
        return self.has_neural_data() and self.has_position_data()

    def get_fps(self) -> float:
        """Get frames per second from metadata."""
        return self.task_metadata.get("neural_metadata", {}).get(
            "fps", config.NEURAL_SAMPLING_RATE
        )


class DataDiscovery:
    """
    Discover and catalog all experimental data in the data directory.

    This class recursively scans the data directory, identifies all sessions,
    loads associated metadata, and provides methods to query and filter sessions.

    Attributes
    ----------
    data_root : Path
        Root directory containing experimental data
    sessions : List[DataSession]
        List of discovered sessions
    animals : List[str]
        List of unique animal IDs
    dates : List[str]
        List of unique dates
    tasks : List[str]
        List of unique tasks
    """

    def __init__(self, data_root: Optional[Path] = None):
        """
        Initialize DataDiscovery.

        Parameters
        ----------
        data_root : Path, optional
            Root directory for data. Defaults to config.DATA_DIR
        """
        self.data_root = Path(data_root) if data_root else config.DATA_DIR
        self.sessions: List[DataSession] = []
        self.animals: List[str] = []
        self.dates: List[str] = []
        self.tasks: List[str] = []

        if not self.data_root.exists():
            logger.warning(f"Data root directory does not exist: {self.data_root}")
        else:
            logger.info(f"Initialized DataDiscovery with root: {self.data_root}")

    def scan_data_directory(self) -> List[DataSession]:
        """
        Scan the data directory and discover all sessions.

        Returns
        -------
        List[DataSession]
            List of discovered sessions
        """
        logger.info("Starting data directory scan...")
        self.sessions = []

        if not self.data_root.exists():
            logger.error(f"Data directory not found: {self.data_root}")
            return self.sessions

        # Iterate through animal directories
        for animal_dir in self.data_root.iterdir():
            if not animal_dir.is_dir() or animal_dir.name.startswith("."):
                continue

            animal_id = animal_dir.name
            if not config.validate_animal_id(animal_id):
                logger.warning(f"Skipping invalid animal ID: {animal_id}")
                continue

            logger.info(f"Scanning animal: {animal_id}")

            # Load animal metadata
            animal_metadata = self._load_animal_metadata(animal_dir, animal_id)

            # Iterate through date directories
            for date_dir in animal_dir.iterdir():
                if not date_dir.is_dir() or date_dir.name.startswith("."):
                    continue

                date = date_dir.name
                if not config.validate_date_format(date):
                    logger.warning(f"Skipping invalid date format: {date}")
                    continue

                logger.debug(f"  Scanning date: {date}")

                # Load session metadata
                session_metadata = self._load_session_metadata(date_dir, date)

                # Iterate through task directories
                for task_dir in date_dir.iterdir():
                    if not task_dir.is_dir() or task_dir.name.startswith("."):
                        continue

                    task = task_dir.name
                    logger.debug(f"    Scanning task: {task}")

                    # Get task metadata
                    task_metadata = session_metadata.get("tasks_metadata", {}).get(
                        task, {}
                    )

                    # Find neural and position data
                    neural_path = self._find_neural_data(task_dir)
                    position_path = self._find_position_data(task_dir)

                    if neural_path or position_path:
                        session = DataSession(
                            animal_id=animal_id,
                            date=date,
                            task=task,
                            neural_data_path=neural_path,
                            position_data_path=position_path,
                            animal_metadata=animal_metadata,
                            session_metadata=session_metadata,
                            task_metadata=task_metadata,
                        )

                        self.sessions.append(session)
                        logger.info(f"      ✓ Found session: {session}")

        # Update unique lists
        self._update_unique_values()

        logger.info(
            f"Scan complete. Found {len(self.sessions)} sessions "
            f"from {len(self.animals)} animals"
        )

        return self.sessions

    def _load_animal_metadata(self, animal_dir: Path, animal_id: str) -> Dict:
        """Load animal-level metadata from YAML file."""
        metadata_file = animal_dir / f"{animal_id}.yaml"

        if not metadata_file.exists():
            logger.warning(f"Animal metadata not found: {metadata_file}")
            return {}

        try:
            with open(metadata_file, "r") as f:
                metadata = yaml.safe_load(f)
                logger.debug(f"Loaded animal metadata for {animal_id}")
                return metadata or {}
        except Exception as e:
            logger.error(f"Error loading animal metadata {metadata_file}: {e}")
            return {}

    def _load_session_metadata(self, date_dir: Path, date: str) -> Dict:
        """Load session-level metadata from YAML file."""
        metadata_file = date_dir / f"{date}.yaml"

        if not metadata_file.exists():
            logger.warning(f"Session metadata not found: {metadata_file}")
            return {}

        try:
            with open(metadata_file, "r") as f:
                metadata = yaml.safe_load(f)
                logger.debug(f"Loaded session metadata for {date}")
                return metadata or {}
        except Exception as e:
            logger.error(f"Error loading session metadata {metadata_file}: {e}")
            return {}

    def _find_neural_data(self, task_dir: Path) -> Optional[Path]:
        """Find neural data file in task directory."""
        neural_dir = task_dir / config.NEURAL_DATA_SUBDIR

        if not neural_dir.exists():
            return None

        # Look for files matching the pattern
        files = list(neural_dir.glob(config.NEURAL_DATA_PATTERN))

        if files:
            logger.debug(f"Found neural data: {files[0]}")
            return files[0]

        return None

    def _find_position_data(self, task_dir: Path) -> Optional[Path]:
        """Find position data file in task directory."""
        position_dir = task_dir / config.POSITION_DATA_SUBDIR

        if not position_dir.exists():
            return None

        # Look for files matching the pattern
        files = list(position_dir.glob(config.POSITION_DATA_PATTERN))

        if files:
            logger.debug(f"Found position data: {files[0]}")
            return files[0]

        return None

    def _update_unique_values(self):
        """Update lists of unique animals, dates, and tasks."""
        self.animals = sorted(list(set(s.animal_id for s in self.sessions)))
        self.dates = sorted(list(set(s.date for s in self.sessions)))
        self.tasks = sorted(list(set(s.task for s in self.sessions)))

    def get_sessions_by_animal(self, animal_id: str) -> List[DataSession]:
        """Get all sessions for a specific animal."""
        return [s for s in self.sessions if s.animal_id == animal_id]

    def get_sessions_by_date(self, date: str) -> List[DataSession]:
        """Get all sessions from a specific date."""
        return [s for s in self.sessions if s.date == date]

    def get_sessions_by_task(self, task: str) -> List[DataSession]:
        """Get all sessions for a specific task."""
        return [s for s in self.sessions if s.task == task]

    def get_session(
        self, animal_id: str, date: str, task: str
    ) -> Optional[DataSession]:
        """Get a specific session."""
        for session in self.sessions:
            if (
                session.animal_id == animal_id
                and session.date == date
                and session.task == task
            ):
                return session
        return None

    def get_complete_sessions(self) -> List[DataSession]:
        """Get all sessions that have both neural and position data."""
        return [s for s in self.sessions if s.is_complete()]

    def get_summary(self) -> Dict:
        """
        Get a summary of discovered data.

        Returns
        -------
        Dict
            Summary statistics
        """
        complete_sessions = self.get_complete_sessions()

        return {
            "total_sessions": len(self.sessions),
            "complete_sessions": len(complete_sessions),
            "animals": len(self.animals),
            "dates": len(self.dates),
            "tasks": len(self.tasks),
            "animal_ids": self.animals,
            "date_range": (
                (min(self.dates), max(self.dates)) if self.dates else (None, None)
            ),
            "available_tasks": self.tasks,
        }

    def print_summary(self):
        """Print a formatted summary of discovered data."""
        summary = self.get_summary()

        print("\n" + "=" * 60)
        print("Data Discovery Summary")
        print("=" * 60)
        print(f"Total Sessions:     {summary['total_sessions']}")
        print(f"Complete Sessions:  {summary['complete_sessions']}")
        print(f"Animals:            {summary['animals']}")
        print(f"Dates:              {summary['dates']}")
        print(f"Tasks:              {summary['tasks']}")
        print("\nAnimal IDs:")
        for animal in summary["animal_ids"]:
            n_sessions = len(self.get_sessions_by_animal(animal))
            print(f"  - {animal}: {n_sessions} sessions")

        if summary["date_range"][0]:
            print(
                f"\nDate Range: {summary['date_range'][0]} to {summary['date_range'][1]}"
            )

        print("\nAvailable Tasks:")
        for task in summary["available_tasks"]:
            n_sessions = len(self.get_sessions_by_task(task))
            print(f"  - {task}: {n_sessions} sessions")
        print("=" * 60 + "\n")


def main():
    """Run data discovery as standalone script."""
    discovery = DataDiscovery()
    discovery.scan_data_directory()
    discovery.print_summary()

    # Print details of complete sessions
    complete = discovery.get_complete_sessions()
    if complete:
        print("\nComplete Sessions (with both neural and position data):")
        for session in complete:
            print(f"  {session.animal_id} / {session.date} / {session.task}")
            print(
                f"    Neural:   {session.neural_data_path.name if session.neural_data_path else 'N/A'}"
            )
            print(
                f"    Position: {session.position_data_path.name if session.position_data_path else 'N/A'}"
            )
            print(f"    FPS:      {session.get_fps()} Hz")


if __name__ == "__main__":
    main()
