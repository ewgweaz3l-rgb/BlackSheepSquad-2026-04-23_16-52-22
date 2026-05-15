using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using TMPro;

namespace BlackSheepSquad.Photos
{
    // Attach to a Canvas containing a ScrollRect with a content panel.
    // Expects prefab rows that follow the PhotoRowView contract.
    public class PhotoRecoveryUI : MonoBehaviour
    {
        [SerializeField] private GameObject photoRowPrefab;
        [SerializeField] private Transform contentParent;
        [SerializeField] private Button recoverAllButton;
        [SerializeField] private TextMeshProUGUI statusLabel;

        private readonly List<GameObject> _rows = new();

        private void OnEnable()
        {
            Refresh();
            if (recoverAllButton != null)
                recoverAllButton.onClick.AddListener(OnRecoverAll);
        }

        private void OnDisable()
        {
            if (recoverAllButton != null)
                recoverAllButton.onClick.RemoveListener(OnRecoverAll);
        }

        public void Refresh()
        {
            ClearRows();

            var manager = PhonePhotoManager.Instance;
            if (manager == null) return;

            foreach (var photo in manager.DeletedPhotos)
            {
                var row = Instantiate(photoRowPrefab, contentParent);
                var view = row.GetComponent<PhotoRowView>();
                if (view != null)
                    view.Bind(photo, OnRecoverSingle);
                _rows.Add(row);
            }

            UpdateStatus(manager);
        }

        private void OnRecoverAll()
        {
            var manager = PhonePhotoManager.Instance;
            if (manager == null) return;

            int count = manager.RecoverAll();
            Refresh();

            if (statusLabel != null)
                statusLabel.text = count > 0
                    ? $"Recovered {count} photo{(count == 1 ? "" : "s")}!"
                    : "Nothing to recover.";
        }

        private void OnRecoverSingle(PhonePhoto photo)
        {
            PhonePhotoManager.Instance?.RecoverPhoto(photo.id);
            Refresh();
        }

        private void UpdateStatus(PhonePhotoManager manager)
        {
            if (statusLabel == null) return;
            int count = 0;
            foreach (var _ in manager.DeletedPhotos) count++;
            statusLabel.text = count == 0
                ? "No deleted photos found."
                : $"{count} deleted photo{(count == 1 ? "" : "s")} — recoverable within 30 days.";
        }

        private void ClearRows()
        {
            foreach (var row in _rows) Destroy(row);
            _rows.Clear();
        }
    }
}
