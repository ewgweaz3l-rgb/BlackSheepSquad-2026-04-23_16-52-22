using System;
using UnityEngine;
using UnityEngine.UI;
using TMPro;

namespace BlackSheepSquad.Photos
{
    // Drives one row in the recovery list.
    public class PhotoRowView : MonoBehaviour
    {
        [SerializeField] private RawImage thumbnailImage;
        [SerializeField] private TextMeshProUGUI nameLabel;
        [SerializeField] private TextMeshProUGUI dateLabel;
        [SerializeField] private Button recoverButton;

        private PhonePhoto _photo;
        private Action<PhonePhoto> _onRecover;

        public void Bind(PhonePhoto photo, Action<PhonePhoto> onRecover)
        {
            _photo = photo;
            _onRecover = onRecover;

            if (thumbnailImage != null)
                thumbnailImage.texture = photo.thumbnail;

            if (nameLabel != null)
                nameLabel.text = photo.displayName;

            if (dateLabel != null)
                dateLabel.text = photo.deletedAt.HasValue
                    ? $"Deleted {photo.deletedAt.Value:MMM dd, yyyy}"
                    : string.Empty;

            if (recoverButton != null)
            {
                recoverButton.onClick.RemoveAllListeners();
                recoverButton.onClick.AddListener(OnRecoverClicked);
                recoverButton.interactable = photo.IsRecoverable(DateTime.UtcNow);
            }
        }

        private void OnRecoverClicked() => _onRecover?.Invoke(_photo);
    }
}
